"""QML için Hiyerarşik WBS Görev Listeleme Modeli (QAbstractListModel)."""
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

from core.text_normalization import normalize_search_text
from domain.models.task import Task
from presentation.viewmodels.task_tree import (
    ChildrenMap,
    TreeFacts,
    build_children_map,
    compute_tree_facts,
    is_subtree_all_done,
)

logger = logging.getLogger(__name__)


class TaskItemData:
    """WBS ağacında düzleştirilmiş tek bir satırın meta verileri."""

    def __init__(
        self,
        task: Task,
        level: int,
        wbs_code: str,
        has_children: bool,
        is_expanded: bool,
    ) -> None:
        self.task = task
        self.level = level
        self.wbs_code = wbs_code
        self.has_children = has_children
        self.is_expanded = is_expanded


class TaskListModel(QAbstractListModel):
    """WBS hiyerarşisini QML ListView için düzleştiren ve filtreleyen model."""

    TaskIdRole = Qt.ItemDataRole.UserRole + 1
    ParentIdRole = Qt.ItemDataRole.UserRole + 2
    ProjectIdRole = Qt.ItemDataRole.UserRole + 3
    TitleRole = Qt.ItemDataRole.UserRole + 4
    DescriptionRole = Qt.ItemDataRole.UserRole + 5
    StatusRole = Qt.ItemDataRole.UserRole + 6
    PriorityRole = Qt.ItemDataRole.UserRole + 7
    TaskTypeRole = Qt.ItemDataRole.UserRole + 8
    LevelRole = Qt.ItemDataRole.UserRole + 9
    WbsCodeRole = Qt.ItemDataRole.UserRole + 10
    HasChildrenRole = Qt.ItemDataRole.UserRole + 11
    IsExpandedRole = Qt.ItemDataRole.UserRole + 12
    ChecklistTotalRole = Qt.ItemDataRole.UserRole + 13
    ChecklistDoneRole = Qt.ItemDataRole.UserRole + 14
    DueDateRole = Qt.ItemDataRole.UserRole + 15
    EstimatedMinutesRole = Qt.ItemDataRole.UserRole + 16
    SpentMinutesRole = Qt.ItemDataRole.UserRole + 17
    ChecklistItemsRole = Qt.ItemDataRole.UserRole + 18
    IsChecklistExpandedRole = Qt.ItemDataRole.UserRole + 19

    countChanged = Signal()
    statusFilterChanged = Signal()

    def __init__(self, parent: Optional[Any] = None) -> None:
        super().__init__(parent=parent)
        self._raw_tasks: list[Task] = []
        self._flattened: list[TaskItemData] = []
        self._expanded_overrides: dict[int, bool] = {}
        self._checklist_expanded: set[int] = set()
        self._search_query: str = ""
        self._status_filter: str = "ALL"
        self._priority_filter: str = "ALL"
        self._type_filter: str = "ALL"

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.TaskIdRole: QByteArray(b"taskId"),
            self.ParentIdRole: QByteArray(b"parentId"),
            self.ProjectIdRole: QByteArray(b"projectId"),
            self.TitleRole: QByteArray(b"title"),
            self.DescriptionRole: QByteArray(b"description"),
            self.StatusRole: QByteArray(b"status"),
            self.PriorityRole: QByteArray(b"priority"),
            self.TaskTypeRole: QByteArray(b"taskType"),
            self.LevelRole: QByteArray(b"level"),
            self.WbsCodeRole: QByteArray(b"wbsCode"),
            self.HasChildrenRole: QByteArray(b"hasChildren"),
            self.IsExpandedRole: QByteArray(b"isExpanded"),
            self.ChecklistTotalRole: QByteArray(b"checklistTotal"),
            self.ChecklistDoneRole: QByteArray(b"checklistDone"),
            self.DueDateRole: QByteArray(b"dueDate"),
            self.EstimatedMinutesRole: QByteArray(b"estimatedMinutes"),
            self.SpentMinutesRole: QByteArray(b"spentMinutes"),
            self.ChecklistItemsRole: QByteArray(b"checklistItems"),
            self.IsChecklistExpandedRole: QByteArray(b"isChecklistExpanded"),
        }

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:
        return len(self._flattened)

    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._flattened)):
            return None
        item = self._flattened[index.row()]
        return self._extract_role_data(item, role)

    def _extract_role_data(self, item: TaskItemData, role: int) -> Any:
        extractor = _ROLE_EXTRACTORS.get(role)
        return extractor(self, item) if extractor is not None else None

    def set_tasks(self, tasks: list[Task]) -> None:
        """Yeni görev listesini yükler ve WBS ağacını yeniden kurar."""
        self._raw_tasks = list(tasks)
        self._rebuild_tree()

    @Slot(int)
    def toggleChecklistExpanded(self, task_id: int) -> None:
        """Belirtilen görevin checklist alt panelini açar veya kapatır."""
        if task_id in self._checklist_expanded:
            self._checklist_expanded.remove(task_id)
        else:
            self._checklist_expanded.add(task_id)
        for row, item in enumerate(self._flattened):
            if item.task.id == task_id:
                idx = self.index(row, 0)
                self.dataChanged.emit(idx, idx, [self.IsChecklistExpandedRole])
                return
        self._rebuild_tree()

    @Slot(int)
    def toggleExpanded(self, task_id: int) -> None:
        """Belirtilen görevin alt dalını açar veya kapatır."""
        current_state = self.is_node_expanded(task_id)
        self._expanded_overrides[task_id] = not current_state
        self._rebuild_tree()

    def is_node_expanded(self, task_id: int) -> bool:
        """Belirtilen görevin açık mı kapalı mı olduğunu döndürür."""
        if task_id in self._expanded_overrides:
            return self._expanded_overrides[task_id]
        for item in self._flattened:
            if item.task.id == task_id:
                return item.is_expanded
        node = next((t for t in self._raw_tasks if t.id == task_id), None)
        if not node:
            return False
        children_map = build_children_map(self._raw_tasks)
        if children_map.get(node.id) and is_subtree_all_done(node, children_map):
            return False
        return True

    def expand_node(self, task_id: int) -> None:
        """Belirtilen düğümün yeniden kurulumda açık görünmesini sağlar."""
        self._expanded_overrides[task_id] = True

    def clear_overrides(self) -> None:
        """Kullanıcının açık/kapalı tercihlerini sıfırlar."""
        self._expanded_overrides.clear()
        self._checklist_expanded.clear()

    @Slot(str)
    def setSearchQuery(self, query: str) -> None:
        self._search_query = normalize_search_text(query.strip())
        self._rebuild_tree()

    @Property(str, notify=statusFilterChanged)
    def statusFilter(self) -> str:
        return self._status_filter

    @Slot(str)
    def setStatusFilter(self, status: str) -> None:
        if self._status_filter == status:
            return
        self._status_filter = status
        self.statusFilterChanged.emit()
        self._rebuild_tree()

    @Slot(str)
    def setPriorityFilter(self, priority: str) -> None:
        self._priority_filter = priority
        self._rebuild_tree()

    @Slot(str)
    def setTypeFilter(self, task_type: str) -> None:
        self._type_filter = task_type
        self._rebuild_tree()

    def _matches_filters(self, t: Task) -> bool:
        if self._search_query and self._search_query not in normalize_search_text(t.title):
            return False
        if self._status_filter != "ALL" and t.status != self._status_filter:
            return False
        if self._priority_filter != "ALL" and t.priority != self._priority_filter:
            return False
        if self._type_filter != "ALL" and t.task_type != self._type_filter:
            return False
        return True

    def _rebuild_tree(self) -> None:
        self.beginResetModel()
        self._flattened.clear()
        children_map = build_children_map(self._raw_tasks)
        self._append_visible_rows(children_map, compute_tree_facts(children_map, self._matches_filters))
        self.endResetModel()
        self.countChanged.emit()

    def _resolve_expanded(self, node: Task, has_children: bool, facts: TreeFacts) -> bool:
        """Düğümün açık/kapalı durumunu kullanıcı tercihine, tamamlanma durumuna ve aramaya göre belirler."""
        # Arama sorgusu varsa ve alt görevlerden biri eşleşiyorsa görünür olması için zorunlu aç
        if self._search_query and node.id in facts.with_matching_descendant:
            return True
        if node.id in self._expanded_overrides:
            return self._expanded_overrides[node.id]
        # Alt görevleri olup da kendisi dahil tüm alt görevler bittiyse varsayılan olarak kapalı kalsın
        return not (has_children and node.id in facts.all_done)

    def _append_visible_rows(self, children_map: ChildrenMap, facts: TreeFacts) -> None:
        """Ağacı özyinelemesiz (DFS) gezip filtreye uyan, açık dallardaki satırları ekler."""
        roots = children_map.get(None, [])
        stack = [(node, 0, str(i)) for i, node in enumerate(roots, 1)][::-1]
        while stack:
            node, level, code = stack.pop()
            children = children_map.get(node.id, [])
            is_expanded = self._resolve_expanded(node, bool(children), facts)
            # Filtreye uyuyorsa veya alt görevlerinden biri filtreye uyuyorsa ekle
            if node.id in facts.matching or node.id in facts.with_matching_descendant:
                self._flattened.append(TaskItemData(node, level, code, bool(children), is_expanded))
            if children and is_expanded:
                rows = [(child, level + 1, f"{code}.{i}") for i, child in enumerate(children, 1)]
                stack.extend(reversed(rows))


def _checklist_payload(task: Task) -> list[dict[str, Any]]:
    """Checklist maddelerini sıra indeksine göre QML'in beklediği sözlük listesine çevirir."""
    ordered = sorted(task.checklist_items or [], key=lambda c: (c.order_index or 0, c.id or 0))
    return [{"id": c.id or 0, "text": c.text, "isDone": bool(c.is_done)} for c in ordered]


# Rol → değer çıkarıcı tablosu: yeni rol eklemek tek satırdır, if zinciri büyümez.
_ROLE_EXTRACTORS: dict[int, Callable[[TaskListModel, TaskItemData], Any]] = {
    TaskListModel.TaskIdRole: lambda m, i: i.task.id,
    TaskListModel.ParentIdRole: lambda m, i: i.task.parent_task_id or 0,
    TaskListModel.ProjectIdRole: lambda m, i: i.task.project_id,
    TaskListModel.TitleRole: lambda m, i: i.task.title,
    TaskListModel.DescriptionRole: lambda m, i: i.task.description or "",
    TaskListModel.StatusRole: lambda m, i: i.task.status,
    TaskListModel.PriorityRole: lambda m, i: i.task.priority,
    TaskListModel.TaskTypeRole: lambda m, i: i.task.task_type,
    TaskListModel.LevelRole: lambda m, i: i.level,
    TaskListModel.WbsCodeRole: lambda m, i: i.wbs_code,
    TaskListModel.HasChildrenRole: lambda m, i: i.has_children,
    TaskListModel.IsExpandedRole: lambda m, i: i.is_expanded,
    TaskListModel.ChecklistTotalRole: lambda m, i: len(i.task.checklist_items or []),
    TaskListModel.ChecklistDoneRole: lambda m, i: sum(1 for c in i.task.checklist_items or [] if c.is_done),
    TaskListModel.ChecklistItemsRole: lambda m, i: _checklist_payload(i.task),
    TaskListModel.IsChecklistExpandedRole: lambda m, i: i.task.id in m._checklist_expanded,
    TaskListModel.DueDateRole: lambda m, i: i.task.due_date.isoformat() if i.task.due_date else "",
    TaskListModel.EstimatedMinutesRole: lambda m, i: i.task.estimated_minutes or 0,
    TaskListModel.SpentMinutesRole: lambda m, i: i.task.spent_minutes or 0,
}
