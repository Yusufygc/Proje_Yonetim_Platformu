"""MemoController — Memo sinyalleri ve iş akışı köprüsü."""
from __future__ import annotations

import logging
from typing import Any, Optional

from PySide6.QtCore import QObject, Signal

from controllers.error_handling import reports_errors
from core.workers.worker import Worker
from domain.models.memo import Memo
from services.memo_service import MemoService

logger = logging.getLogger(__name__)


class MemoController(QObject):
    memos_loaded   = Signal(list)
    memo_created   = Signal(object)
    memo_updated   = Signal(object)
    memo_deleted   = Signal(int)
    error_occurred = Signal(str)

    def __init__(self, service: MemoService) -> None:
        super().__init__()
        self._service = service

    def load_all(self) -> None:
        def _fetch() -> list[Memo]:
            return self._service.get_all()

        def _on_error(err: str) -> None:
            logger.error("Memolar yüklenemedi: %s", err)
            self.error_occurred.emit(str(err))

        worker = Worker(_fetch)
        worker.signals.result.connect(self.memos_loaded.emit)
        worker.signals.error.connect(_on_error)
        worker.start()

    @reports_errors("Not oluşturulurken hata oluştu.", fallback=False)
    def create(self, title: str, body: str = "", drawing_data: str | None = None) -> bool:
        memo = self._service.create(title, body, drawing_data)
        self.memo_created.emit(memo)
        return True

    @reports_errors("Not güncellenirken hata oluştu.", fallback=False)
    def update(self, memo_id: int, **kwargs: Any) -> bool:
        memo = self._service.update(memo_id, **kwargs)
        self.memo_updated.emit(memo)
        return True

    @reports_errors("Not silinirken hata oluştu.", fallback=False)
    def delete(self, memo_id: int) -> bool:
        self._service.delete(memo_id)
        self.memo_deleted.emit(memo_id)
        return True

    def get_sync(self, memo_id: int) -> Optional[Memo]:
        return self._service.get_by_id_optional(memo_id)

    @reports_errors("Notlar sıralanırken hata oluştu.", fallback=False)
    def reorder(self, ordered_ids: list[int]) -> bool:
        self._service.reorder(ordered_ids)
        return True
