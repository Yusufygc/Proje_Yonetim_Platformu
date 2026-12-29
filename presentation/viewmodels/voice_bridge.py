"""QML Sesli Metin Tanıma Köprüsü (VoiceBridge)."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from app import config
from presentation.utils.i18n import tr

if TYPE_CHECKING:
    from app.di_container import DIContainer
    from core.workers.transcription_worker import TranscriptionWorker

logger = logging.getLogger(__name__)

_IDLE_UNLOAD_MS = 600_000  # 10 dakika kullanılmayan ses modeli bellekten bırakılır


class VoiceBridge(QObject):
    """QML kontrolleri için whisper.cpp ses tanıma köprüsü."""

    listeningChanged = Signal(bool)
    processingChanged = Signal(bool)
    statusTextChanged = Signal(str)
    textTranscribed = Signal(str)
    partialChanged = Signal(str)
    activeOwnerChanged = Signal(str)

    def __init__(self, container: DIContainer, parent: Optional[QObject] = None) -> None:
        super().__init__(parent=parent)
        self._container = container
        self._event_bus = container.event_bus
        self._worker: Optional[TranscriptionWorker] = None
        self._is_listening: bool = False
        self._is_processing: bool = False
        self._stage: str = ""
        self._status_text: str = ""
        self._partial_text: str = ""
        self._active_owner: str = ""
        self._download_toast_shown: bool = False
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setInterval(_IDLE_UNLOAD_MS)
        self._idle_timer.timeout.connect(self._unload_idle_model)

    def _unload_idle_model(self) -> None:
        # Ana iş parçacığında çalışır; bu sırada yeni bir dinleme araya giremez.
        if self._worker is None:
            self._container.speech_service.unload()

    @Property(bool, notify=listeningChanged)
    def isListening(self) -> bool:
        return self._is_listening

    @Property(bool, notify=processingChanged)
    def isProcessing(self) -> bool:
        return self._is_processing

    @Property(str, notify=statusTextChanged)
    def statusText(self) -> str:
        return self._status_text

    @Property(str, notify=partialChanged)
    def partialText(self) -> str:
        return self._partial_text

    @Property(str, notify=activeOwnerChanged)
    def activeOwner(self) -> str:
        """Dinlemeyi başlatan mikrofon düğmesinin kimliği; metni yalnızca o düğme alır."""
        return self._active_owner

    @Slot(str)
    def toggleListeningFor(self, owner: str) -> None:
        """Dinleme açıksa durdurur; indirmedeyse iptal eder; kapalıysa `owner` adına başlatır."""
        if self._is_listening:
            self.stopListening()
            return
        if self._is_processing:
            if self._stage == "downloading" and self._worker is not None:
                self._worker.stop()
            return
        self._active_owner = owner
        self.activeOwnerChanged.emit(owner)
        self.startListening()

    @Slot()
    def startListening(self) -> None:
        """Arka plan ses tanıma işçisini başlatır."""
        if self._is_listening or self._is_processing:
            return
        self._idle_timer.stop()
        try:
            from core.workers.transcription_worker import TranscriptionWorker  # noqa: PLC0415

            service = self._container.speech_service
            worker = TranscriptionWorker(service)
            worker.signals.started.connect(self._on_started)
            worker.signals.state_changed.connect(self._on_state_changed)
            worker.signals.download_progress.connect(self._on_download_progress)
            worker.signals.final.connect(self._on_final)
            worker.signals.partial.connect(self._on_partial)
            worker.signals.error.connect(self._on_error)
            worker.signals.finished.connect(self._on_finished)
            self._worker = worker
            self._download_toast_shown = False
            self._set_processing(True)
            worker.start()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to start voice listening: %s", exc)
            self._on_error(str(exc))

    @Slot()
    def stopListening(self) -> None:
        """Aktif ses kaydını durdurur; yazıya çevirme arka planda devam eder."""
        if not self._is_listening or self._worker is None:
            return
        self._worker.stop()
        self._set_listening(False)
        self._set_processing(True)

    @Slot()
    def shutdown(self) -> None:
        """Uygulama kapanırken aktif ses işçisini güvenli biçimde durdurur."""
        self._idle_timer.stop()
        if self._worker is not None:
            self._worker.stop()

    def _set_listening(self, value: bool) -> None:
        if self._is_listening == value:
            return
        self._is_listening = value
        self.listeningChanged.emit(value)

    def _set_processing(self, value: bool) -> None:
        if self._is_processing == value:
            return
        self._is_processing = value
        self.processingChanged.emit(value)

    def _set_status_text(self, text: str) -> None:
        if self._status_text == text:
            return
        self._status_text = text
        self.statusTextChanged.emit(text)

    def _set_partial_text(self, text: str) -> None:
        if self._partial_text == text:
            return
        self._partial_text = text
        self.partialChanged.emit(text)

    def _on_started(self) -> None:
        self._stage = "recording"
        self._set_processing(False)
        self._set_listening(True)
        self._set_partial_text("")
        self._set_status_text(tr("voice_listening_status", "Dinleniyor..."))

    def _on_state_changed(self, state: str) -> None:
        self._stage = state
        if state == "downloading":
            self._set_processing(True)
            self._set_status_text(
                tr("voice_downloading_status", "Ses modeli indiriliyor (%{percent})...").format(
                    percent=0
                )
            )
            self._publish_download_toast()
            return
        if state == "loading":
            self._set_processing(True)
            self._set_status_text(tr("voice_loading_status", "Ses modeli yükleniyor..."))
            return
        if state == "transcribing":
            self._set_listening(False)
            self._set_processing(True)
            self._set_status_text(tr("voice_transcribing_status", "Yazıya çevriliyor..."))

    def _publish_download_toast(self) -> None:
        if self._download_toast_shown or not self._event_bus:
            return
        self._download_toast_shown = True
        _, _, size_mb = config.resolve_whisper_preset(self._container.prefs.load_speech_model())
        self._event_bus.publish(
            "toast.show",
            message=tr(
                "voice_model_downloading_size_toast",
                "Türkçe ses modeli ilk kullanım için indiriliyor (~{size_mb} MB)...",
            ).format(size_mb=size_mb),
            type_="info",
        )

    def _on_download_progress(self, percent: int) -> None:
        if self._stage != "downloading":
            return
        self._set_status_text(
            tr("voice_downloading_status", "Ses modeli indiriliyor (%{percent})...").format(
                percent=percent
            )
        )

    def _on_final(self, text: str) -> None:
        self._set_partial_text("")
        cleaned = text.strip()
        if cleaned:
            self.textTranscribed.emit(cleaned)

    def _on_partial(self, text: str) -> None:
        self._set_partial_text(text.strip())

    def _on_finished(self) -> None:
        self._worker = None
        self._idle_timer.start()
        self._stage = ""
        self._set_listening(False)
        self._set_processing(False)
        self._set_partial_text("")
        self._set_status_text("")

    def _on_error(self, message: str) -> None:
        self._on_finished()
        if self._event_bus:
            self._event_bus.publish(
                "toast.show",
                message=tr(
                    "voice_error_toast",
                    "Ses tanıma hatası: {msg}",
                ).format(msg=message),
                type_="error",
            )
