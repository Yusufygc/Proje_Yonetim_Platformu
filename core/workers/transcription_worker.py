"""Mikrofon kaydı ve whisper.cpp tabanlı konuşma tanıma arka plan işçisi.

UI thread'i bloke etmemek için QThreadPool üzerinde çalışır.
Model diskte yoksa ilk kullanımda otomatik indirir; kayıt stop() çağrılana kadar
veya azami kayıt süresi dolana kadar devam eder, ardından tek seferde metne çevirir.
"""
from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, Any

import numpy as np
import numpy.typing as npt
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from core.exceptions.speech_exceptions import (
    MicrophoneUnavailableError,
    SpeechDownloadCancelledError,
    SpeechModelNotFoundError,
)
from services.speech.speech_to_text_service import SAMPLE_RATE

if TYPE_CHECKING:
    from services.speech.speech_to_text_service import SpeechToTextService

logger = logging.getLogger(__name__)

BLOCK_SIZE = 1600  # 16 kHz'de 100 ms
MAX_RECORDING_SECONDS = 120
_MAX_SAMPLES = SAMPLE_RATE * MAX_RECORDING_SECONDS


class TranscriptionSignals(QObject):
    """TranscriptionWorker → UI thread arası sinyal köprüsü."""

    started = Signal()
    partial = Signal(str)
    final = Signal(str)
    error = Signal(str)
    finished = Signal()
    state_changed = Signal(str)      # "downloading" | "loading" | "recording" | "transcribing"
    download_progress = Signal(int)  # 0..100


class TranscriptionWorker(QRunnable):
    """Mikrofon sesini kaydedip whisper.cpp ile Türkçe metne çevirir."""

    _active_workers: set[TranscriptionWorker] = set()

    def __init__(self, service: SpeechToTextService) -> None:
        super().__init__()
        self.setAutoDelete(False)
        self.signals = TranscriptionSignals()
        self._service = service
        self._stop_flag = threading.Event()
        self._chunks: list[npt.NDArray[np.float32]] = []
        self._chunks_lock = threading.Lock()
        self._recorded_samples = 0

    @Slot()
    def run(self) -> None:
        """Arka plan iş parçacığında model hazırlığı, kayıt ve çıkarım yürütür."""
        try:
            self._prepare_model()
            if self._stop_flag.is_set():
                return
            audio = self._record_audio()
            if audio.size == 0:
                return
            self._transcribe_audio(audio)
        except SpeechDownloadCancelledError:
            logger.info("Speech model download cancelled by user")
        except (SpeechModelNotFoundError, MicrophoneUnavailableError) as exc:
            logger.error("Speech error: %s", exc)
            self.signals.error.emit(str(exc))
        except Exception as exc:
            logger.exception("Unexpected speech recognition error")
            self.signals.error.emit(f"Sesli komut hatası: {exc}")
        finally:
            self.signals.finished.emit()
            TranscriptionWorker._active_workers.discard(self)

    def _prepare_model(self) -> None:
        """Modeli indirip/yükleyip hazır duruma getirir."""
        if not self._service.is_model_available():
            self.signals.state_changed.emit("downloading")
        elif not self._service.is_loaded():
            self.signals.state_changed.emit("loading")
        self._service.ensure_loaded(
            progress_cb=self.signals.download_progress.emit,
            cancel_event=self._stop_flag,
            auto_download=True,
        )

    def _record_audio(self) -> npt.NDArray[np.float32]:
        """stop() çağrılana veya azami süre dolana kadar mikrofon sesini toplar."""
        try:
            import sounddevice as sd  # noqa: PLC0415
        except ImportError as exc:
            raise MicrophoneUnavailableError(
                "sounddevice kurulu değil. Çalıştırın: pip install sounddevice"
            ) from exc

        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                dtype="float32",
                channels=1,
                callback=self._on_audio_chunk,
            ):
                self.signals.state_changed.emit("recording")
                self.signals.started.emit()
                while not self._stop_flag.wait(timeout=0.05):
                    continue
        except sd.PortAudioError as exc:
            raise MicrophoneUnavailableError(
                f"Mikrofon kullanılamıyor. Lütfen bağlantınızı kontrol edin. ({exc})"
            ) from exc

        return self._collect_audio()

    def _on_audio_chunk(
        self, indata: npt.NDArray[np.float32], frames: int, time: Any, status: Any
    ) -> None:
        """PortAudio callback'inden gelen float32 ses bloğunu RAM'de biriktirir."""
        if status:
            logger.warning("Audio input stream status: %s", status)
        with self._chunks_lock:
            if self._recorded_samples >= _MAX_SAMPLES:
                self._stop_flag.set()
                return
            self._chunks.append(np.array(indata[:, 0], dtype=np.float32, copy=True))
            self._recorded_samples += frames

    def _collect_audio(self) -> npt.NDArray[np.float32]:
        """Toplanan ses parçalarını tek boyutlu float32 dizisinde birleştirir."""
        with self._chunks_lock:
            if not self._chunks:
                return np.empty(0, dtype=np.float32)
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
            self._chunks.clear()
            self._recorded_samples = 0
        return audio

    def _transcribe_audio(self, audio: npt.NDArray[np.float32]) -> None:
        """Kaydedilen sesi servise gönderip sonuç boş değilse `final` sinyali yayar."""
        self.signals.state_changed.emit("transcribing")
        text = self._service.transcribe(audio).strip()
        if text:
            self.signals.final.emit(text)

    def start(self) -> None:
        """Worker'i QThreadPool'a ekler ve GC'ye karşı referansı korur."""
        TranscriptionWorker._active_workers.add(self)
        QThreadPool.globalInstance().start(self)

    def stop(self) -> None:
        """Ses kaydını veya model indirmesini durdurma bayrağı set eder (thread-safe)."""
        self._stop_flag.set()
