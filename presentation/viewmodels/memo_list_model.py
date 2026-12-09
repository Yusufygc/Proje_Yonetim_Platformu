"""QML için Notlarım (Memo) Listeleme Modeli (QAbstractListModel)."""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any, Optional

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QPersistentModelIndex,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import QTextDocument

from core.text_normalization import normalize_search_text
from domain.models.memo import Memo

logger = logging.getLogger(__name__)


def _clean_body_markdown(text: Optional[str]) -> str:
    if not text:
        return ""
    lower = text.lower()
    if "<!doctype" in lower or "<html" in lower or "<body" in lower:
        doc = QTextDocument()
        doc.setHtml(text)
        return doc.toMarkdown().strip()
    return text


class MemoListModel(QAbstractListModel):
    """Notların QML GridView/ListView içinde listelenmesini ve filtrelenmesini sağlar."""

    IdRole = Qt.ItemDataRole.UserRole + 1
    TitleRole = Qt.ItemDataRole.UserRole + 2
    BodyRole = Qt.ItemDataRole.UserRole + 3
    DrawingDataRole = Qt.ItemDataRole.UserRole + 4
    SortOrderRole = Qt.ItemDataRole.UserRole + 5
    UpdatedAtRole = Qt.ItemDataRole.UserRole + 6

    countChanged = Signal()

    def __init__(self, parent: Optional[Any] = None) -> None:
        super().__init__(parent=parent)
        self._all_memos: list[Memo] = []
        self._filtered_memos: list[Memo] = []
        self._search_query: str = ""

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.IdRole: QByteArray(b"memoId"),
            self.TitleRole: QByteArray(b"title"),
            self.BodyRole: QByteArray(b"body"),
            self.DrawingDataRole: QByteArray(b"drawingData"),
            self.SortOrderRole: QByteArray(b"sortOrder"),
            self.UpdatedAtRole: QByteArray(b"updatedAt"),
        }

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:
        return len(self._filtered_memos)

    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._filtered_memos)):
            return None
        extractor = _ROLE_EXTRACTORS.get(role)
        return extractor(self._filtered_memos[index.row()]) if extractor is not None else None

    def set_memos(self, memos: list[Memo]) -> None:
        self._all_memos = list(memos)
        self._apply_filter()

    @Slot(str)
    def setSearchQuery(self, query: str) -> None:
        self._search_query = normalize_search_text(query.strip())
        self._apply_filter()

    def _apply_filter(self) -> None:
        self.beginResetModel()
        if not self._search_query:
            self._filtered_memos = list(self._all_memos)
        else:
            q = self._search_query
            self._filtered_memos = [
                m for m in self._all_memos
                if q in normalize_search_text(m.title) or q in normalize_search_text(m.body)
            ]
        self.endResetModel()
        self.countChanged.emit()


# Rol → alan çıkarıcı tablosu: yeni rol eklemek tek satırdır, if zinciri büyümez.
_ROLE_EXTRACTORS: dict[int, Callable[[Memo], Any]] = {
    MemoListModel.IdRole: lambda m: m.id,
    MemoListModel.TitleRole: lambda m: m.title,
    MemoListModel.BodyRole: lambda m: _clean_body_markdown(m.body),
    MemoListModel.DrawingDataRole: lambda m: m.drawing_data or "",
    MemoListModel.SortOrderRole: lambda m: m.sort_order,
    MemoListModel.UpdatedAtRole: lambda m: m.updated_at.strftime("%d.%m.%Y %H:%M") if m.updated_at else "",
}
