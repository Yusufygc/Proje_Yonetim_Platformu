"""QML için Proje Listeleme ve Filtreleme Modeli (QAbstractListModel)."""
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

from core.text_normalization import normalize_search_text
from domain.models.project import Project

logger = logging.getLogger(__name__)


class ProjectListModel(QAbstractListModel):
    """Projelerin QML ListView içinde filtrelenebilir ve sıralanabilir olarak sunulmasını sağlar."""

    IdRole = Qt.ItemDataRole.UserRole + 1
    TitleRole = Qt.ItemDataRole.UserRole + 2
    DescriptionRole = Qt.ItemDataRole.UserRole + 3
    StatusRole = Qt.ItemDataRole.UserRole + 4
    PriorityRole = Qt.ItemDataRole.UserRole + 5
    HealthRole = Qt.ItemDataRole.UserRole + 6
    ProgressRole = Qt.ItemDataRole.UserRole + 7
    ProjectTypeRole = Qt.ItemDataRole.UserRole + 8
    TargetDateRole = Qt.ItemDataRole.UserRole + 9
    GithubRepoRole = Qt.ItemDataRole.UserRole + 10
    LocalPathRole = Qt.ItemDataRole.UserRole + 11
    IsArchivedRole = Qt.ItemDataRole.UserRole + 12

    countChanged = Signal()

    def __init__(self, parent: Optional[Any] = None) -> None:
        super().__init__(parent=parent)
        self._all_projects: list[Project] = []
        self._filtered_projects: list[Project] = []
        self._search_query: str = ""
        self._status_filter: str = "ALL"

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.IdRole: QByteArray(b"projectId"),
            self.TitleRole: QByteArray(b"title"),
            self.DescriptionRole: QByteArray(b"description"),
            self.StatusRole: QByteArray(b"status"),
            self.PriorityRole: QByteArray(b"priority"),
            self.HealthRole: QByteArray(b"health"),
            self.ProgressRole: QByteArray(b"progress"),
            self.ProjectTypeRole: QByteArray(b"projectType"),
            self.TargetDateRole: QByteArray(b"targetDate"),
            self.GithubRepoRole: QByteArray(b"githubRepo"),
            self.LocalPathRole: QByteArray(b"localPath"),
            self.IsArchivedRole: QByteArray(b"isArchived"),
        }

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:
        return len(self._filtered_projects)

    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._filtered_projects)):
            return None

        project = self._filtered_projects[index.row()]
        return self._get_field_by_role(project, role)

    def _get_field_by_role(self, project: Project, role: int) -> Any:
        extractor = _FIELD_EXTRACTORS.get(role)
        return extractor(project) if extractor is not None else None

    def set_projects(self, projects: list[Project]) -> None:
        """Yeni proje listesini atar ve filtreyi uygular."""
        self._all_projects = list(projects)
        self._apply_filter()

    @Slot(str)
    def setSearchQuery(self, query: str) -> None:
        self._search_query = normalize_search_text(query.strip())
        self._apply_filter()

    @Slot(str)
    def setStatusFilter(self, status: str) -> None:
        self._status_filter = status
        self._apply_filter()

    def _apply_filter(self) -> None:
        self.beginResetModel()
        filtered: list[Project] = []
        for p in self._all_projects:
            if not self._matches_filter(p):
                continue
            filtered.append(p)
        self._filtered_projects = filtered
        self.endResetModel()
        self.countChanged.emit()

    def _matches_filter(self, project: Project) -> bool:
        if self._status_filter != "ALL":
            p_status = str(project.status.value if hasattr(project.status, "value") else project.status)
            if p_status != self._status_filter:
                return False
        if not self._search_query:
            return True
        title = normalize_search_text(project.title)
        desc = normalize_search_text(project.short_description)
        p_type = normalize_search_text(project.project_type)
        return self._search_query in title or self._search_query in desc or self._search_query in p_type


def _enum_text(value: Any) -> str:
    """Enum üyesinin ya da düz metnin değerini QML'e metin olarak verir."""
    return str(value.value if hasattr(value, "value") else value)


# Rol → alan çıkarıcı tablosu: yeni rol eklemek tek satırdır, if zinciri büyümez.
_FIELD_EXTRACTORS: dict[int, Callable[[Project], Any]] = {
    ProjectListModel.IdRole: lambda p: p.id,
    ProjectListModel.TitleRole: lambda p: p.title,
    ProjectListModel.DescriptionRole: lambda p: p.short_description or "",
    ProjectListModel.StatusRole: lambda p: _enum_text(p.status),
    ProjectListModel.PriorityRole: lambda p: _enum_text(p.priority),
    ProjectListModel.HealthRole: lambda p: _enum_text(p.health),
    ProjectListModel.ProgressRole: lambda p: int(p.progress_percent or 0),
    ProjectListModel.ProjectTypeRole: lambda p: p.project_type or "",
    ProjectListModel.TargetDateRole: lambda p: p.start_date.strftime("%d.%m.%Y") if p.start_date else "",
    ProjectListModel.GithubRepoRole: lambda p: p.github_url or "",
    ProjectListModel.LocalPathRole: lambda p: p.docs_url or "",
    ProjectListModel.IsArchivedRole: lambda p: bool(p.is_archived),
}
