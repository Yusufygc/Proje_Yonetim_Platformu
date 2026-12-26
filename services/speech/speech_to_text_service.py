"""whisper.cpp (pywhispercpp) tabanlı, çevrimdışı Türkçe konuşma-metin servisi.

Model ilk kullanımda (ensure_loaded çağrısında) yüklenir; boot'ta yüklenmez.
Ağır işlem olduğu için ensure_loaded() ve transcribe() her zaman Worker içinden çağrılmalıdır.
"""
from __future__ import annotations

import gc
import logging
import os
import re
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from core.exceptions.speech_exceptions import SpeechModelNotFoundError
from services.speech.model_downloader import download_whisper_model

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MIN_AUDIO_SAMPLES = int(SAMPLE_RATE * 0.3)
SILENCE_RMS_THRESHOLD = 0.002
_LOW_ENERGY_HALLUCINATION_RMS = 0.006
_TRIM_BLOCK_SAMPLES = int(SAMPLE_RATE * 0.1)
_TRIM_PAD_BLOCKS = 2
_NON_SPEECH_RE = re.compile(r"^\s*[\[\(].*[\]\)]\s*$")
_SILENCE_HALLUCINATIONS = frozenset({
    "altyazı m.k.",
    "altyazı m.k",
    "izlediğiniz için teşekkürler.",
    "izlediğiniz için teşekkürler",
})


def _windows_short_path(path: str) -> str:
    """Windows'ta ASCII dışı karakter içeren yolu 8.3 kısa biçime çevirir.

    Dönüştürülemezse veya platform Windows değilse yol olduğu gibi döner.
    """
    if sys.platform != "win32":
        return path
    try:
        from ctypes import create_unicode_buffer, windll, wintypes  # noqa: PLC0415

        get_short_path = windll.kernel32.GetShortPathNameW
        get_short_path.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        get_short_path.restype = wintypes.DWORD

        size = 256
        while True:
            buffer = create_unicode_buffer(size)
            needed = get_short_path(path, buffer, size)
            if needed == 0:
                return path
            if needed < size:
                return str(buffer.value)
            size = needed
    except (OSError, AttributeError) as exc:
        logger.warning("Short path resolution failed: %s", exc)
        return path


def _default_thread_count() -> int:
    """CPU çekirdek sayısına göre Qt arayüzünü boğmayan Whisper iş parçacığı sayısını döndürür."""
    return min(8, max(4, (os.cpu_count() or 4) // 2))


def _compute_audio_ctx(sample_count: int) -> int:
    """Ses süresine göre dinamik Whisper encoder penceresi (`audio_ctx`) hesaplar."""
    duration_s = sample_count / SAMPLE_RATE
    frames = int(((duration_s + 2.5) * 50 + 63) // 64) * 64
    frames = max(320, min(1500, frames))
    return 0 if frames >= 1344 else frames


def _trim_silence(samples: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
    """Baş ve sondaki sessiz 0.1 sn bloklarını 0.2 sn pay bırakarak kırpar."""
    block_count = samples.size // _TRIM_BLOCK_SAMPLES
    if block_count == 0:
        return samples
    blocks = samples[: block_count * _TRIM_BLOCK_SAMPLES].reshape(block_count, _TRIM_BLOCK_SAMPLES)
    rms_values = np.sqrt(np.mean(blocks * blocks, axis=1))
    active = np.flatnonzero(rms_values >= SILENCE_RMS_THRESHOLD)
    if active.size == 0:
        return np.empty(0, dtype=np.float32)
    start_block = max(0, int(active[0]) - _TRIM_PAD_BLOCKS)
    end_block = min(block_count, int(active[-1]) + 1 + _TRIM_PAD_BLOCKS)
    start = start_block * _TRIM_BLOCK_SAMPLES
    end = min(samples.size, end_block * _TRIM_BLOCK_SAMPLES)
    return np.ascontiguousarray(samples[start:end], dtype=np.float32)


def _clean_segments(segments: list[Any], rms: float) -> str:
    """Parantez içi gürültü etiketlerini ve düşük enerjili halüsinasyonları temizler."""
    parts: list[str] = []
    for segment in segments:
        text = str(getattr(segment, "text", "")).strip()
        if not text or _NON_SPEECH_RE.match(text):
            continue
        if rms < _LOW_ENERGY_HALLUCINATION_RMS and text.casefold() in _SILENCE_HALLUCINATIONS:
            continue
        parts.append(text)
    return " ".join(parts).strip()


class SpeechToTextService:
    """whisper.cpp model yaşam döngüsünü ve metin dönüştürme çağrılarını yönetir.

    Tek sorumluluk: model çözümleme/indirme/yükleme ve çıkarım. Ses yakalamak bu
    sınıfın görevi değildir; TranscriptionWorker bu servisi tüketir.
    """

    def __init__(
        self,
        model_path: Path,
        fallback_dirs: tuple[Path, ...] = (),
        download_url: str = "",
        language: str = "tr",
        n_threads: int | None = None,
    ) -> None:
        self._model_path = model_path
        self._fallback_dirs = fallback_dirs
        self._download_url = download_url
        self._language = language
        self._n_threads = n_threads if n_threads is not None else _default_thread_count()
        self._model: Any | None = None
        self._load_lock = threading.Lock()
        self._transcribe_lock = threading.Lock()

    def resolve_existing_model(self) -> Path | None:
        """Önce birincil model yolunu, yoksa ikincil dizinleri kontrol edip mevcut dosyayı döndürür."""
        if self._model_path.is_file():
            return self._model_path
        filename = self._model_path.name
        for directory in self._fallback_dirs:
            candidate = directory / filename
            if candidate.is_file():
                return candidate
        return None

    def is_model_available(self) -> bool:
        """Model dosyasının diskte hazır olup olmadığını döndürür."""
        return self.resolve_existing_model() is not None

    def is_loaded(self) -> bool:
        """Modelin belleğe yüklenmiş olup olmadığını döndürür."""
        return self._model is not None

    def unload(self) -> None:
        """Modeli bellekten bırakır; bir sonraki kullanımda yeniden yüklenir."""
        with self._load_lock, self._transcribe_lock:
            if self._model is None:
                return
            self._model = None
        gc.collect()
        logger.info("whisper.cpp model unloaded.")

    def ensure_loaded(
        self,
        progress_cb: Callable[[int], None] | None = None,
        cancel_event: threading.Event | None = None,
        auto_download: bool = False,
    ) -> None:
        """Modeli belleğe yükler (idempotent, thread-safe); gerekirse indirir."""
        with self._load_lock:
            if self._model is not None:
                return
            resolved = self._resolve_or_download(progress_cb, cancel_event, auto_download)
            self._load_model(resolved)

    def _resolve_or_download(
        self,
        progress_cb: Callable[[int], None] | None,
        cancel_event: threading.Event | None,
        auto_download: bool,
    ) -> Path:
        """Mevcut model yolunu bulur; yoksa yalnızca izin verildiğinde indirir."""
        existing = self.resolve_existing_model()
        if existing is not None:
            return existing
        if auto_download and self._download_url:
            return download_whisper_model(
                url=self._download_url,
                target_path=self._model_path,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
            )
        raise SpeechModelNotFoundError(
            f"Whisper ses modeli bulunamadı: {self._model_path}\n"
            f"İndirme adresi: {self._download_url or 'https://huggingface.co/ggerganov/whisper.cpp'}"
        )

    def _load_model(self, model_file: Path) -> None:
        """GGML modelini pywhispercpp üzerinden belleğe yükler; kilit altında çağrılır."""
        try:
            from pywhispercpp.model import Model  # noqa: PLC0415
        except ImportError as exc:
            raise SpeechModelNotFoundError(
                "pywhispercpp kütüphanesi kurulu değil. Çalıştırın: pip install pywhispercpp"
            ) from exc

        model_path = _windows_short_path(str(model_file))
        logger.info(
            "Loading whisper.cpp model: %s (short path: %s, threads: %d)",
            model_file,
            model_path,
            self._n_threads,
        )
        # PyInstaller --windowed modunda sys.stderr None olabilir; yönlendirme kapalı tutulur.
        self._model = Model(
            model_path,
            n_threads=self._n_threads,
            redirect_whispercpp_logs_to=False,
            print_realtime=False,
            print_progress=False,
            print_timestamps=False,
            no_context=True,
            suppress_blank=True,
            suppress_nst=True,
        )
        logger.info("whisper.cpp model loaded.")

    def transcribe(
        self,
        audio: npt.NDArray[np.float32],
        *,
        fast_preview: bool = False,
    ) -> str:
        """16 kHz mono float32 ses dizisini metne dönüştürür; kısa/sessiz sesleri eler."""
        if self._model is None:
            raise SpeechModelNotFoundError(
                "Model yüklenmemiş; transcribe() öncesinde ensure_loaded() çağrılmalı."
            )
        if audio.size < MIN_AUDIO_SAMPLES:
            return ""
        raw = np.ascontiguousarray(audio.reshape(-1), dtype=np.float32)
        trimmed = _trim_silence(raw)
        if trimmed.size < MIN_AUDIO_SAMPLES:
            return ""
        rms = float(np.sqrt(np.mean(trimmed * trimmed)))
        if rms < SILENCE_RMS_THRESHOLD:
            return ""
        return self._run_inference(trimmed, rms, fast_preview)

    def _run_inference(
        self,
        samples: npt.NDArray[np.float32],
        rms: float,
        fast_preview: bool,
    ) -> str:
        """C++ geri çağrısı olmadan hızlı greedy çıkarım yürütür ve özeti loglar."""
        model = self._model
        if model is None:
            raise SpeechModelNotFoundError(
                "Model yüklenmemiş; transcribe() öncesinde ensure_loaded() çağrılmalı."
            )
        audio_ctx = _compute_audio_ctx(samples.size)
        started_at = time.perf_counter()
        # abort_callback geçilmez: C++ içinden Python GIL edinimi Windows'ta yarış yaratır.
        with self._transcribe_lock:
            segments = model.transcribe(
                samples,
                language=self._language,
                audio_ctx=audio_ctx,
                no_context=True,
                suppress_blank=True,
                suppress_nst=True,
                single_segment=fast_preview,
                temperature_inc=0.0,
                greedy={"best_of": 1},
            )
        cleaned = _clean_segments(list(segments), rms)
        elapsed_s = time.perf_counter() - started_at
        logger.info(
            "Whisper transcription finished: duration=%.2fs elapsed=%.2fs rms=%.4f ctx=%d preview=%s chars=%d",
            samples.size / SAMPLE_RATE,
            elapsed_s,
            rms,
            audio_ctx,
            fast_preview,
            len(cleaned),
        )
        return cleaned
