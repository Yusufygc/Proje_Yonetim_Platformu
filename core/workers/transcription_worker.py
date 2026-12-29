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
from services.speech.audio_processing import block_rms, is_speech_block
from services.speech.speech_to_text_service import MIN_AUDIO_SAMPLES, SAMPLE_RATE

if TYPE_CHECKING:
    from services.speech.speech_to_text_service import SpeechToTextService

logger = logging.getLogger(__name__)

BLOCK_SIZE = 1600  # 16 kHz'de 100 ms
MAX_RECORDING_SECONDS = 120
_MAX_SAMPLES = SAMPLE_RATE * MAX_RECORDING_SECONDS
_PRE_ROLL_BLOCKS = 4  # 0.4 sn ön-tampon
_SPEECH_ONSET_BLOCKS = 2  # en az 200 ms ardışık konuşma olmadan kayıt başlamaz
_INITIAL_NOISE_FLOOR_RMS = 0.002
_NOISE_FLOOR_MIN = 0.0005
_NOISE_FLOOR_MAX = 0.025

PREVIEW_MIN_INITIAL_SAMPLES = int(SAMPLE_RATE * 1.6)
PREVIEW_INTERVAL_SECONDS = 1.8
PREVIEW_MIN_NEW_SAMPLES = int(SAMPLE_RATE * 0.9)
PREVIEW_MAX_SAMPLES = SAMPLE_RATE * 8
PAUSE_COMMIT_SECONDS = 1.5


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
        self._onset_blocks: list[npt.NDArray[np.float32]] = []
        self._chunks: list[npt.NDArray[np.float32]] = []
        self._chunks_lock = threading.Lock()
        self._noise_floor_rms = _INITIAL_NOISE_FLOOR_RMS
        self._recorded_samples = 0
        self._utterance_samples = 0
        self._has_speech = False
        self._last_speech_time = 0.0
        self._last_preview_time = 0.0
        self._last_preview_samples = 0
        self._has_emitted_preview = False

    @Slot()
    def run(self) -> None:
        """Arka plan iş parçacığında model hazırlığı, kayıt/önizleme ve son onay yürütür."""
        try:
            self._prepare_model()
            if self._stop_flag.is_set():
                return
            audio, had_speech, _last_speech = self._record_and_stream()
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
        """Uyarlamalı konuşma bandı VAD ile tekil gürültüleri eler, konuşmayı tampona aktarır."""
        now = time.monotonic()
        with self._chunks_lock:
            if self._recorded_samples >= _MAX_SAMPLES:
                self._stop_flag.set()
                return
            self._recorded_samples += chunk.size
            if is_speech_block(chunk, self._noise_floor_rms):
                self._handle_speech_chunk(chunk, now)
            elif self._has_speech:
                self._chunks.append(chunk)
                self._utterance_samples += chunk.size
            else:
                self._handle_idle_chunk(chunk)

    def _handle_speech_chunk(self, chunk: npt.NDArray[np.float32], now: float) -> None:
        """Ardışık konuşma onaylanınca ön tamponla birlikte cümle tamponunu başlatır."""
        if self._has_speech:
            self._chunks.append(chunk)
            self._utterance_samples += chunk.size
            self._last_speech_time = now
            return
        self._onset_blocks.append(chunk)
        if len(self._onset_blocks) < _SPEECH_ONSET_BLOCKS:
            return
        lead = list(self._pre_roll) + self._onset_blocks
        self._chunks.extend(lead)
        self._utterance_samples += sum(b.size for b in lead)
        self._pre_roll.clear()
        self._onset_blocks.clear()
        self._has_speech = True
        self._last_speech_time = now

    def _handle_idle_chunk(self, chunk: npt.NDArray[np.float32]) -> None:
        """Konuşma yokken gürültü tabanını EMA ile günceller ve ön tamponu kaydırır."""
        if self._onset_blocks:
            self._pre_roll.extend(self._onset_blocks)
            self._onset_blocks.clear()
        self._pre_roll.append(chunk)
        rms = block_rms(chunk)
        updated = 0.85 * self._noise_floor_rms + 0.15 * rms
        self._noise_floor_rms = float(np.clip(updated, _NOISE_FLOOR_MIN, _NOISE_FLOOR_MAX))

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
                self._emit_preview(utterance_samples)

    def _should_emit_preview(self, now: float, utterance_samples: int) -> bool:
        """İlk önizleme için 1.6 sn, sonrakiler için yeterli süre ve yeni ses arar."""
        if not self._has_emitted_preview:
            return utterance_samples >= PREVIEW_MIN_INITIAL_SAMPLES
        enough_time = now - self._last_preview_time >= PREVIEW_INTERVAL_SECONDS
        enough_audio = utterance_samples - self._last_preview_samples >= PREVIEW_MIN_NEW_SAMPLES
        return enough_time and enough_audio

    def _emit_preview(self, utterance_samples: int) -> None:
        """Son 8 sn kesitten yalnızca canlı gösterim için hızlı önizleme üretir."""
        if self._stop_flag.is_set():
            return
        snapshot = self._snapshot_utterance(PREVIEW_MAX_SAMPLES)
        if snapshot.size < MIN_AUDIO_SAMPLES:
            return
        preview = self._service.transcribe(snapshot, fast_preview=True).strip()
        self._last_preview_time = time.monotonic()
        self._last_preview_samples = utterance_samples
        self._has_emitted_preview = True
        if not self._stop_flag.is_set() and preview:
            self.signals.partial.emit(preview)

    def _commit_utterance(self) -> None:
        """Duraklamada tam cümle tamponunu nihai ayarlarla (`fast_preview=False`) çözer."""
        audio, had_speech, _last_speech = self._take_utterance()
        if not had_speech or audio.size < MIN_AUDIO_SAMPLES:
            return
        text = self._service.transcribe(audio, fast_preview=False).strip()
        self.signals.partial.emit("")
        if text:
            self.signals.final.emit(text)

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
            self._has_emitted_preview = False
            self._onset_blocks.clear()
            if not self._chunks:
                return np.empty(0, dtype=np.float32), False, last_speech
            audio: npt.NDArray[np.float32] = np.concatenate(self._chunks).astype(
                np.float32, copy=False
            )
            self._chunks.clear()
        return audio, had_speech, last_speech

    def _finalize_audio(self, audio: npt.NDArray[np.float32]) -> None:
        """Kayıt durdurulduğunda tam cümle tamponunu nihai ayarlarla kesinleştirir."""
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
