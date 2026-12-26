"""Mikrofon kaydı ve whisper.cpp tabanlı canlı önizlemeli konuşma tanıma işçisi.

UI thread'i bloke etmemek için QThreadPool üzerinde çalışır.
Model diskte yoksa ilk kullanımda otomatik indirir; kayıt sırasında periyodik
`partial` önizlemeler üretir, kısa duraklamada cümleyi otomatik onaylar ve
stop() çağrıldığında kalan sesi tek seferde son kez metne çevirir.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import TYPE_CHECKING, Any

import numpy as np
import numpy.typing as npt
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from core.exceptions.speech_exceptions import (
    MicrophoneUnavailableError,
    SpeechDownloadCancelledError,
    SpeechModelNotFoundError,
)
from services.speech.speech_to_text_service import MIN_AUDIO_SAMPLES, SAMPLE_RATE

if TYPE_CHECKING:
    from services.speech.speech_to_text_service import SpeechToTextService

logger = logging.getLogger(__name__)

BLOCK_SIZE = 1600  # 16 kHz'de 100 ms
MAX_RECORDING_SECONDS = 120
_MAX_SAMPLES = SAMPLE_RATE * MAX_RECORDING_SECONDS

SPEECH_ACTIVE_RMS = 0.006
PREVIEW_INTERVAL_SECONDS = 1.4
PREVIEW_MIN_NEW_SAMPLES = int(SAMPLE_RATE * 0.6)
PREVIEW_MAX_SAMPLES = SAMPLE_RATE * 12
PAUSE_COMMIT_SECONDS = 1.8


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
    """Mikrofon sesini kaydedip whisper.cpp ile canlı önizlemeli Türkçe metne çevirir."""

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
        self._utterance_samples = 0
        self._has_speech = False
        self._last_speech_time = 0.0
        self._last_preview_time = 0.0
        self._last_preview_samples = 0

    @Slot()
    def run(self) -> None:
        """Arka plan iş parçacığında model hazırlığı, kayıt/önizleme ve son çıkarım yürütür."""
        try:
            self._prepare_model()
            if self._stop_flag.is_set():
                return
            audio, had_speech = self._record_and_stream()
            if had_speech and audio.size >= MIN_AUDIO_SAMPLES:
                self._finalize_audio(audio)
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

    def _record_and_stream(self) -> tuple[npt.NDArray[np.float32], bool]:
        """Mikrofonu açık tutarken canlı önizleme ve duraklama onay döngüsünü yürütür."""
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
                self._run_stream_loop()
        except sd.PortAudioError as exc:
            raise MicrophoneUnavailableError(
                f"Mikrofon kullanılamıyor. Lütfen bağlantınızı kontrol edin. ({exc})"
            ) from exc

        return self._take_utterance()

    def _run_stream_loop(self) -> None:
        """stop() çağrılana kadar duraklama onayı ve periyodik önizleme üretir."""
        while not self._stop_flag.wait(timeout=0.15):
            now = time.monotonic()
            with self._chunks_lock:
                has_speech = self._has_speech
                last_speech = self._last_speech_time
                utterance_samples = self._utterance_samples
            if not has_speech or utterance_samples < MIN_AUDIO_SAMPLES:
                continue
            if now - last_speech >= PAUSE_COMMIT_SECONDS:
                self._commit_utterance()
                continue
            if self._should_emit_preview(now, utterance_samples):
                self._emit_preview(now, utterance_samples)

    def _should_emit_preview(self, now: float, utterance_samples: int) -> bool:
        """Yeni bir canlı önizleme çıkarımı başlatılıp başlatılmayacağını döndürür."""
        enough_time = now - self._last_preview_time >= PREVIEW_INTERVAL_SECONDS
        enough_audio = utterance_samples - self._last_preview_samples >= PREVIEW_MIN_NEW_SAMPLES
        return enough_time and enough_audio

    def _commit_utterance(self) -> None:
        """Duraklama algılandığında aktif cümleyi kesinleştirip metin olarak yayar."""
        audio, had_speech = self._take_utterance()
        if not had_speech or audio.size < MIN_AUDIO_SAMPLES:
            return
        text = self._service.transcribe(audio, fast_preview=False).strip()
        self.signals.partial.emit("")
        if text:
            self.signals.final.emit(text)

    def _emit_preview(self, now: float, utterance_samples: int) -> None:
        """Tamponu silmeden hızlı önizleme çıkarımı yapıp `partial` sinyali yayar."""
        snapshot = self._snapshot_utterance(PREVIEW_MAX_SAMPLES)
        if snapshot.size < MIN_AUDIO_SAMPLES:
            return
        self._last_preview_time = now
        self._last_preview_samples = utterance_samples
        preview = self._service.transcribe(
            snapshot,
            fast_preview=True,
            abort_callback=self._stop_flag.is_set,
        ).strip()
        if not self._stop_flag.is_set() and preview:
            self.signals.partial.emit(preview)

    def _on_audio_chunk(
        self, indata: npt.NDArray[np.float32], frames: int, _time_info: Any, status: Any
    ) -> None:
        """PortAudio callback'inden gelen float32 ses bloğunu biriktirir ve konuşma izler."""
        if status:
            logger.warning("Audio input stream status: %s", status)
        chunk = np.array(indata[:, 0], dtype=np.float32, copy=True)
        rms = float(np.sqrt(np.mean(chunk * chunk)))
        now = time.monotonic()
        with self._chunks_lock:
            if self._recorded_samples >= _MAX_SAMPLES:
                self._stop_flag.set()
                return
            self._chunks.append(chunk)
            self._recorded_samples += frames
            self._utterance_samples += frames
            if rms >= SPEECH_ACTIVE_RMS:
                self._has_speech = True
                self._last_speech_time = now

    def _snapshot_utterance(self, max_samples: int) -> npt.NDArray[np.float32]:
        """Aktif cümle tamponunun son `max_samples` örneğini silmeden kopyalar."""
        with self._chunks_lock:
            if not self._chunks:
                return np.empty(0, dtype=np.float32)
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
        return audio[-max_samples:] if audio.size > max_samples else audio

    def _take_utterance(self) -> tuple[npt.NDArray[np.float32], bool]:
        """Aktif cümle tamponunu alıp bir sonraki cümle için temizler."""
        with self._chunks_lock:
            had_speech = self._has_speech
            self._has_speech = False
            self._utterance_samples = 0
            self._last_preview_samples = 0
            if not self._chunks:
                return np.empty(0, dtype=np.float32), False
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
            self._chunks.clear()
        return audio, had_speech

    def _finalize_audio(self, audio: npt.NDArray[np.float32]) -> None:
        """Kayıt durdurulduğunda kalan sesi son kez işler ve önizlemeyi temizler."""
        self.signals.state_changed.emit("transcribing")
        text = self._service.transcribe(audio, fast_preview=False).strip()
        self.signals.partial.emit("")
        if text:
            self.signals.final.emit(text)

    def start(self) -> None:
        """Worker'i QThreadPool'a ekler ve GC'ye karşı referansı korur."""
        TranscriptionWorker._active_workers.add(self)
        QThreadPool.globalInstance().start(self)

    def stop(self) -> None:
        """Ses kaydını veya model indirmesini durdurma bayrağı set eder (thread-safe)."""
        self._stop_flag.set()
