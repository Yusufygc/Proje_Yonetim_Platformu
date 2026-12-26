"""Mikrofon kaydı ve whisper.cpp tabanlı canlı önizlemeli konuşma tanıma işçisi.

UI thread'i bloke etmemek için QThreadPool üzerinde çalışır.
PortAudio C callback'i yerine saf Python okuma iş parçacığı (`stream.read`) kullanılır;
böylece C++ çıkarımı ile yabancı C iş parçacığı arasında GIL çakışması oluşmaz.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import deque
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
_PRE_ROLL_BLOCKS = 3  # 0.3 sn ön-tampon

SPEECH_ACTIVE_RMS = 0.006
PREVIEW_INTERVAL_SECONDS = 2.0
PREVIEW_MIN_NEW_SAMPLES = int(SAMPLE_RATE * 0.6)
PREVIEW_MAX_SAMPLES = SAMPLE_RATE * 6
PAUSE_COMMIT_SECONDS = 1.6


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
        self._pre_roll: deque[npt.NDArray[np.float32]] = deque(maxlen=_PRE_ROLL_BLOCKS)
        self._chunks: list[npt.NDArray[np.float32]] = []
        self._chunks_lock = threading.Lock()
        self._recorded_samples = 0
        self._utterance_samples = 0
        self._has_speech = False
        self._last_speech_time = 0.0
        self._last_preview_time = 0.0
        self._last_preview_samples = 0
        self._last_preview_text = ""
        self._last_preview_speech_time = 0.0

    @Slot()
    def run(self) -> None:
        """Arka plan iş parçacığında model hazırlığı, kayıt/önizleme ve son onay yürütür."""
        try:
            self._prepare_model()
            if self._stop_flag.is_set():
                return
            audio, had_speech, last_speech = self._record_and_stream()
            if had_speech and audio.size >= MIN_AUDIO_SAMPLES:
                self._finalize_audio(audio, last_speech)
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

    def _record_and_stream(self) -> tuple[npt.NDArray[np.float32], bool, float]:
        """Callback'siz mikrofon akışını açar ve saf Python okuyucu iş parçacığıyla besler."""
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
            ) as stream:
                reader = threading.Thread(
                    target=self._capture_loop,
                    args=(stream, sd.PortAudioError),
                    daemon=True,
                )
                reader.start()
                self.signals.state_changed.emit("recording")
                self.signals.started.emit()
                try:
                    self._run_stream_loop()
                finally:
                    self._stop_flag.set()
                    reader.join(timeout=2.0)
        except sd.PortAudioError as exc:
            raise MicrophoneUnavailableError(
                f"Mikrofon kullanılamıyor. Lütfen bağlantınızı kontrol edin. ({exc})"
            ) from exc

        return self._take_utterance()

    def _capture_loop(self, stream: Any, port_audio_error: type[BaseException]) -> None:
        """stop() set olana kadar bloklayıcı `stream.read()` ile ses blokları toplar."""
        while not self._stop_flag.is_set():
            try:
                indata, overflowed = stream.read(BLOCK_SIZE)
            except port_audio_error as exc:
                logger.warning("Audio input read stopped: %s", exc)
                self._stop_flag.set()
                return
            if overflowed:
                logger.debug("Audio input buffer overflowed")
            self._append_chunk(np.array(indata[:, 0], dtype=np.float32, copy=True))

    def _append_chunk(self, chunk: npt.NDArray[np.float32]) -> None:
        """Konuşma yoksa 0.3 sn ön-tampon tutar; konuşma başlayınca cümle tamponuna aktarır."""
        rms = float(np.sqrt(np.mean(chunk * chunk)))
        now = time.monotonic()
        with self._chunks_lock:
            if self._recorded_samples >= _MAX_SAMPLES:
                self._stop_flag.set()
                return
            self._recorded_samples += chunk.size
            if rms >= SPEECH_ACTIVE_RMS:
                if not self._has_speech:
                    self._chunks.extend(self._pre_roll)
                    self._utterance_samples += sum(b.size for b in self._pre_roll)
                    self._pre_roll.clear()
                    self._has_speech = True
                self._last_speech_time = now
            if self._has_speech:
                self._chunks.append(chunk)
                self._utterance_samples += chunk.size
            else:
                self._pre_roll.append(chunk)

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
                self._emit_preview(utterance_samples, last_speech)

    def _should_emit_preview(self, now: float, utterance_samples: int) -> bool:
        """Önceki önizlemenin bitişinden itibaren yeterli süre ve yeni ses birikti mi?"""
        enough_time = now - self._last_preview_time >= PREVIEW_INTERVAL_SECONDS
        enough_audio = utterance_samples - self._last_preview_samples >= PREVIEW_MIN_NEW_SAMPLES
        return enough_time and enough_audio

    def _emit_preview(self, utterance_samples: int, snapshot_speech_time: float) -> None:
        """Son 6 sn kesitten hızlı önizleme üretip bitiş zamanını ve önbelleği günceller."""
        snapshot = self._snapshot_utterance(PREVIEW_MAX_SAMPLES)
        if snapshot.size < MIN_AUDIO_SAMPLES:
            return
        preview = self._service.transcribe(snapshot, fast_preview=True).strip()
        self._last_preview_time = time.monotonic()
        self._last_preview_samples = utterance_samples
        if not self._stop_flag.is_set() and preview:
            self._last_preview_text = preview
            self._last_preview_speech_time = snapshot_speech_time
            self.signals.partial.emit(preview)

    def _commit_utterance(self) -> None:
        """Duraklamada yeni konuşma yoksa önbellekten anında, varsa hızlı çıkarımla yazar."""
        audio, had_speech, last_speech = self._take_utterance()
        if not had_speech or audio.size < MIN_AUDIO_SAMPLES:
            return
        text = self._resolve_final_text(audio, last_speech)
        self._reset_preview_cache()
        self.signals.partial.emit("")
        if text:
            self.signals.final.emit(text)

    def _resolve_final_text(self, audio: npt.NDArray[np.float32], last_speech: float) -> str:
        """Önizlemeden sonra yeni konuşma yoksa 0 ms'de önbellekteki metni döndürür."""
        if self._last_preview_text and last_speech <= self._last_preview_speech_time:
            return self._last_preview_text
        return self._service.transcribe(audio, fast_preview=False).strip()

    def _reset_preview_cache(self) -> None:
        """Bir sonraki cümle için önizleme önbelleğini sıfırlar."""
        self._last_preview_text = ""
        self._last_preview_speech_time = 0.0

    def _snapshot_utterance(self, max_samples: int) -> npt.NDArray[np.float32]:
        """Aktif cümle tamponunun son `max_samples` örneğini silmeden kopyalar."""
        with self._chunks_lock:
            if not self._chunks:
                return np.empty(0, dtype=np.float32)
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
        return audio[-max_samples:] if audio.size > max_samples else audio

    def _take_utterance(self) -> tuple[npt.NDArray[np.float32], bool, float]:
        """Aktif cümle tamponunu alıp bir sonraki cümle için temizler."""
        with self._chunks_lock:
            had_speech = self._has_speech
            last_speech = self._last_speech_time
            self._has_speech = False
            self._utterance_samples = 0
            self._last_preview_samples = 0
            if not self._chunks:
                return np.empty(0, dtype=np.float32), False, last_speech
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
            self._chunks.clear()
        return audio, had_speech, last_speech

    def _finalize_audio(self, audio: npt.NDArray[np.float32], last_speech: float) -> None:
        """Kayıt durdurulduğunda kalan sesi kesinleştirir ve önizlemeyi temizler."""
        self.signals.state_changed.emit("transcribing")
        text = self._resolve_final_text(audio, last_speech)
        self._reset_preview_cache()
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
