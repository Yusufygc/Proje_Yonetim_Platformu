"""whisper.cpp (pywhispercpp) tabanlı, çevrimdışı Türkçe konuşma-metin servisi.

Model ilk kullanımda (ensure_loaded çağrısında) yüklenir; boot'ta yüklenmez.
Ağır işlem olduğu için ensure_loaded() ve transcribe() her zaman Worker içinden çağrılmalıdır.
"""
from __future__ import annotations

import gc
import logging
import math
import os
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from core.exceptions.speech_exceptions import SpeechModelNotFoundError
from services.speech.audio_processing import (
    MIN_AUDIO_SAMPLES,
    SAMPLE_RATE,
    SILENCE_RMS_THRESHOLD,
    prepare_audio_for_whisper,
    trim_silence,
)
from services.speech.model_downloader import download_whisper_model
from services.speech.text_cleaner import clean_segments

logger = logging.getLogger(__name__)

# Geriye uyumluluk takma adları
_trim_silence = trim_silence
_clean_segments = clean_segments
__all__ = [
    "MIN_AUDIO_SAMPLES",
    "SAMPLE_RATE",
    "SILENCE_RMS_THRESHOLD",
    "SpeechToTextService",
]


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
    """Ses süresine göre dinamik ve güvenli Whisper encoder penceresi (`audio_ctx`) hesaplar."""
    duration_s = sample_count / SAMPLE_RATE
    frames = int(((duration_s + 3.5) * 50 + 63) // 64) * 64
    frames = max(512, min(1500, frames))
    return 0 if frames >= 1344 else frames


def _mean_probability(segments: list[Any]) -> float:
    """Sonlu güven skoruna sahip segmentlerin ortalamasını döndürür (yoksa NaN)."""
    probs = [
        float(getattr(seg, "probability", math.nan))
        for seg in segments
    ]
    finite = [p for p in probs if math.isfinite(p)]
    return sum(finite) / len(finite) if finite else math.nan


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
        self._pending_switch: tuple[Path, str] | None = None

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

    def switch_model(self, model_path: Path, download_url: str) -> None:
        """Aktif Whisper model yolunu değiştirir; çıkarım sürüyorsa UI thread'i bloklamaz."""
        had_model = False
        with self._load_lock:
            if not self._transcribe_lock.acquire(blocking=False):
                self._pending_switch = (model_path, download_url)
                logger.info("whisper.cpp model switch deferred until inference ends: %s", model_path.name)
                return
            try:
                self._pending_switch = None
                had_model = self._apply_model_target(model_path, download_url)
            finally:
                self._transcribe_lock.release()
        if had_model:
            gc.collect()
        logger.info("whisper.cpp model switched to: %s", model_path.name)

    def _apply_model_target(self, model_path: Path, download_url: str) -> bool:
        """Kilit altındayken model yolunu günceller ve yüklü modeli bırakır."""
        if self._model_path == model_path and self._download_url == download_url:
            return False
        had_model = self._model is not None
        self._model_path = model_path
        self._download_url = download_url
        self._model = None
        return had_model

    def _flush_pending_switch(self) -> bool:
        """`_transcribe_lock` altındayken ertelenmiş model değişimini uygular."""
        with self._load_lock:
            pending = self._pending_switch
            if pending is None:
                return False
            self._pending_switch = None
            return self._apply_model_target(*pending)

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
        """16 kHz mono float32 sesi ön işler, konuşma yoksa eler ve metne dönüştürür."""
        if self._model is None:
            raise SpeechModelNotFoundError(
                "Model yüklenmemiş; transcribe() öncesinde ensure_loaded() çağrılmalı."
            )
        prepared, speech_rms = prepare_audio_for_whisper(audio)
        if prepared.size < MIN_AUDIO_SAMPLES:
            return ""
        return self._run_inference(prepared, speech_rms, fast_preview)

    def _run_inference(
        self,
        samples: npt.NDArray[np.float32],
        speech_rms: float,
        fast_preview: bool,
    ) -> str:
        """C++ geri çağrısı olmadan entropi/logprob korumalı çıkarım yürütür."""
        model = self._model
        if model is None:
            raise SpeechModelNotFoundError(
                "Model yüklenmemiş; transcribe() öncesinde ensure_loaded() çağrılmalı."
            )
        audio_ctx = _compute_audio_ctx(samples.size)
        started_at = time.perf_counter()
        # abort_callback geçilmez: C++ içinden Python GIL edinimi Windows'ta yarış yaratır.
        with self._transcribe_lock:
            raw_segments = model.transcribe(
                samples,
                language=self._language,
                audio_ctx=audio_ctx,
                no_context=True,
                suppress_blank=True,
                suppress_nst=True,
                single_segment=False,
                temperature=0.0,
                temperature_inc=0.2,
                entropy_thold=2.2,
                logprob_thold=-1.0,
                no_speech_thold=0.6,
                max_tokens=96 if fast_preview else 128,
                greedy={"best_of": 1 if fast_preview else 2},
                extract_probability=True,
            )
            switched = self._flush_pending_switch()
        if switched:
            gc.collect()
        segments = list(raw_segments)
        duration_s = samples.size / SAMPLE_RATE
        cleaned = clean_segments(segments, speech_rms, duration_s=duration_s)
        self._log_transcription(duration_s, time.perf_counter() - started_at, speech_rms, audio_ctx, fast_preview, segments, cleaned)
        return cleaned

    @staticmethod
    def _log_transcription(
        duration_s: float,
        elapsed_s: float,
        rms: float,
        audio_ctx: int,
        fast_preview: bool,
        segments: list[Any],
        cleaned: str,
    ) -> None:
        """Çıkarım süresini, güven skorunu ve çıktı uzunluğunu yapılandırılmış loglar."""
        logger.info(
            "Whisper transcription finished: duration=%.2fs elapsed=%.2fs rms=%.4f ctx=%d preview=%s prob=%.2f chars=%d",
            duration_s,
            elapsed_s,
            rms,
            audio_ctx,
            fast_preview,
            _mean_probability(segments),
            len(cleaned),
        )
