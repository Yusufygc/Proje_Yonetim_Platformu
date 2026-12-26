"""whisper.cpp (pywhispercpp) tabanlı, çevrimdışı Türkçe konuşma-metin servisi.

Model ilk kullanımda (ensure_loaded çağrısında) yüklenir; boot'ta yüklenmez.
Ağır işlem olduğu için ensure_loaded() ve transcribe() her zaman Worker içinden çağrılmalıdır.
"""
from __future__ import annotations

import logging
import os
import re
import sys
import threading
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
_NON_SPEECH_RE = re.compile(r"^\s*[\[\(].*[\]\)]\s*$")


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
    """CPU çekirdek sayısına göre makul Whisper çıkarım iş parçacığı sayısını döndürür."""
    return min(6, max(2, (os.cpu_count() or 4) // 2))


def _clean_segments(segments: list[Any]) -> str:
    """Parantez içi gürültü etiketlerini ve boş parçaları ayıklayıp metni birleştirir."""
    parts: list[str] = []
    for segment in segments:
        text = str(getattr(segment, "text", "")).strip()
        if not text or _NON_SPEECH_RE.match(text):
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

    def transcribe(self, audio: npt.NDArray[np.float32]) -> str:
        """16 kHz mono float32 ses dizisini metne dönüştürür; kısa/sessiz sesleri eler."""
        if self._model is None:
            raise SpeechModelNotFoundError(
                "Model yüklenmemiş; transcribe() öncesinde ensure_loaded() çağrılmalı."
            )
        if audio.size < MIN_AUDIO_SAMPLES:
            return ""
        samples = np.ascontiguousarray(audio.reshape(-1), dtype=np.float32)
        rms = float(np.sqrt(np.mean(samples * samples)))
        if rms < SILENCE_RMS_THRESHOLD:
            return ""
        with self._transcribe_lock:
            segments = self._model.transcribe(
                samples,
                language=self._language,
                no_context=True,
                suppress_blank=True,
                suppress_nst=True,
            )
        return _clean_segments(list(segments))
