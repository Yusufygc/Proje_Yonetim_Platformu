"""QML için Proje Listeleme ve Filtreleme Modeli (QAbstractListModel)."""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any, Optional

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QPersistentModelIndex,
    Qt,
    Signal,
    Slot,
)

from core.text_normalization import normalize_search_text, turkish_lower
from domain.models.project import Project
from presentation.viewmodels.qt_properties import variant_map_property
from services.stage_service import resolve_project_progress

logger = logging.getLogger(__name__)

_PRIORITY_RANK: dict[str, int] = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
}
_STATUS_KEYS: tuple[str, ...] = (
    "ACTIVE",
    "PLANNED",
    "ON_HOLD",
    "BLOCKED",
    "COMPLETED",
    "CANCELLED",
)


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
    StartDateRole = Qt.ItemDataRole.UserRole + 13

    countChanged = Signal()
    sortByChanged = Signal()

    def __init__(self, parent: Optional[Any] = None) -> None:
        super().__init__(parent=parent)
        self._all_projects: list[Project] = []
        self._filtered_projects: list[Project] = []
        self._search_query: str = ""
        self._status_filter: str = "ALL"
        self._sort_key: str = "default"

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
            self.StartDateRole: QByteArray(b"startDate"),
        }

    @Property(int, notify=countChanged)
    def count(self) -> int:
        return len(self._filtered_projects)

    @Property(int, notify=countChanged)
    def totalCount(self) -> int:
        return len(self._all_projects)

    @Property(str, notify=sortByChanged)
    def sortBy(self) -> str:
        return self._sort_key

    @variant_map_property(notify=countChanged)
    def statusCounts(self) -> dict[str, int]:
        counts: dict[str, int] = {"ALL": len(self._all_projects)}
        for key in _STATUS_KEYS:
            counts[key] = 0
        for proj in self._all_projects:
            status = _enum_text(proj.status)
            counts[status] = counts.get(status, 0) + 1
        return counts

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

    @Slot(str)
    def setSortBy(self, sort_key: str) -> None:
        if self._sort_key == sort_key:
            return
        self._sort_key = sort_key
        self.sortByChanged.emit()
        self._apply_filter()

    def _apply_filter(self) -> None:
        self.beginResetModel()
        filtered = [p for p in self._all_projects if self._matches_filter(p)]
        self._filtered_projects = _sort_projects(filtered, self._sort_key)
        self.endResetModel()
        self.countChanged.emit()

    def _matches_filter(self, project: Project) -> bool:
        if self._status_filter != "ALL":
            if _enum_text(project.status) != self._status_filter:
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


def _sort_projects(projects: list[Project], sort_key: str) -> list[Project]:
    """Seçilen sıralama anahtarına göre projelerin yeni sıralı listesini döndürür."""
    if sort_key == "priority":
        return sorted(
            projects,
            key=lambda p: (_PRIORITY_RANK.get(_enum_text(p.priority), 99), turkish_lower(p.title)),
        )
    if sort_key == "progress_desc":
        return sorted(
            projects,
            key=lambda p: (-resolve_project_progress(p), turkish_lower(p.title)),
        )
    if sort_key == "title_asc":
        return sorted(projects, key=lambda p: turkish_lower(p.title))
    return projects


# Rol → alan çıkarıcı tablosu: yeni rol eklemek tek satırdır, if zinciri büyümez.
_FIELD_EXTRACTORS: dict[int, Callable[[Project], Any]] = {
    ProjectListModel.IdRole: lambda p: p.id,
    ProjectListModel.TitleRole: lambda p: p.title,
    ProjectListModel.DescriptionRole: lambda p: p.short_description or "",
    ProjectListModel.StatusRole: lambda p: _enum_text(p.status),
    ProjectListModel.PriorityRole: lambda p: _enum_text(p.priority),
    ProjectListModel.HealthRole: lambda p: _enum_text(p.health),
    ProjectListModel.ProgressRole: lambda p: resolve_project_progress(p),
    ProjectListModel.ProjectTypeRole: lambda p: p.project_type or "",
    ProjectListModel.StartDateRole: lambda p: p.start_date.strftime("%d.%m.%Y") if p.start_date else "",
    ProjectListModel.TargetDateRole: lambda p: p.completed_at.strftime("%d.%m.%Y") if p.completed_at else "",
    ProjectListModel.GithubRepoRole: lambda p: p.github_url or "",
    ProjectListModel.LocalPathRole: lambda p: p.docs_url or "",
    ProjectListModel.IsArchivedRole: lambda p: bool(p.is_archived),
}
