"""QML Görevler (WBS) Görünümü için ViewModel Köprüsü."""
from __future__ import annotations

import logging
from collections import Counter
from typing import TYPE_CHECKING, Any, Optional

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtGui import QGuiApplication

from core.events.app_events import TASK_FOCUS_REQUESTED
from domain.models.task import Task
from presentation.utils.i18n import tr
from presentation.viewmodels.error_reporting import forward_errors_to_toast
from presentation.viewmodels.qt_properties import variant_list_property
from presentation.viewmodels.task_clipboard import collect_task_copy_lines
from presentation.viewmodels.task_list_model import TaskListModel
from presentation.viewmodels.task_reorder import compute_relative_move
from presentation.viewmodels.task_undo import (
    restore_task_status,
    restore_task_subtree,
    snapshot_task_subtree,
)

if TYPE_CHECKING:
    from app.di_container import DIContainer

logger = logging.getLogger(__name__)

class TaskViewModel(QObject):
    """Görevler (WBS) modülünün QML kullanıcı arayüzü ile iş katmanı arasındaki köprüsü."""

    selectedProjectChanged = Signal(int)
    selectedTaskChanged = Signal()
    projectsChanged = Signal()
    statsChanged = Signal()

    def __init__(self, container: DIContainer, parent: Optional[QObject] = None) -> None:
        super().__init__(parent=parent)
        self._container = container
        self._task_controller = container.task_controller
        self._project_controller = container.project_controller
        self._event_bus = container.event_bus
        self._prefs = container.prefs

        self._task_model = TaskListModel(parent=self)
        self._projects: list[dict[str, Any]] = []
        self._selected_project_id: int = self._prefs.load_last_task_project_id()
        self._loaded_tasks_project_id: int = 0
        self._selected_task_id: int = 0

        self._tasks_cache: list[Task] = []
        self._status_counts: Counter[str] = Counter()
        self._connect_signals()
        self._subscribe_events()
        self.loadProjects()

    def _connect_signals(self) -> None:
        forward_errors_to_toast(self._event_bus, self._task_controller)
        self._task_controller.tasks_loaded.connect(self._on_tasks_loaded)
        self._task_controller.task_created.connect(self._on_task_modified)
        self._task_controller.task_updated.connect(self._on_task_modified)
        self._task_controller.task_deleted.connect(self._on_task_deleted)
        self._project_controller.projects_loaded.connect(self._on_projects_loaded)

    def _subscribe_events(self) -> None:
        # Görev değişiklikleri controller sinyallerinden gelir; aynı olayı EventBus'tan da dinlemek
        # listeyi iki kez yükletiyordu.
        self._event_bus.subscribe(TASK_FOCUS_REQUESTED, self._on_task_focus_requested)
        for evt in ("project.created", "project.archived", "project.restored", "project.deleted", "idea.converted"):
            self._event_bus.subscribe(evt, self._on_bus_project_changed)

    # ── Properties ──────────────────────────────────────────────────────────

    @Property(QObject, constant=True)
    def taskModel(self) -> TaskListModel:
        return self._task_model

    @variant_list_property(notify=projectsChanged)
    def projects(self) -> list[dict[str, Any]]:
        return self._projects

    @Property(int, notify=selectedProjectChanged)
    def selectedProjectId(self) -> int:
        return self._selected_project_id

    @Property(int, notify=selectedTaskChanged)
    def selectedTaskId(self) -> int:
        return self._selected_task_id

    @Property(int, notify=statsChanged)
    def totalTasks(self) -> int:
        return len(self._tasks_cache)

    @Property(int, notify=statsChanged)
    def completedTasks(self) -> int:
        return self._status_counts["DONE"]

    @Property(int, notify=statsChanged)
    def inProgressTasks(self) -> int:
        return self._status_counts["IN_PROGRESS"]

    @Property(int, notify=statsChanged)
    def blockedTasks(self) -> int:
        return self._status_counts["BLOCKED"]

    # ── Controller & Event Callbacks ────────────────────────────────────────

    def _on_projects_loaded(self, projects: list[Any]) -> None:
        self._projects = [{"id": p.id, "title": p.title} for p in projects]
        self.projectsChanged.emit()

        if not self._projects:
            self._selected_project_id = 0
            self._loaded_tasks_project_id = 0
            self.selectedProjectChanged.emit(0)
            self._apply_tasks([])
            return

        if any(p["id"] == self._selected_project_id for p in self._projects):
            if self._loaded_tasks_project_id != self._selected_project_id:
                self._loaded_tasks_project_id = self._selected_project_id
                self.selectedProjectChanged.emit(self._selected_project_id)
                self._task_controller.load_tasks(self._selected_project_id)
        else:
            self.selectProject(self._projects[0]["id"])

    def _on_tasks_loaded(self, project_id: int, tasks: list[Task]) -> None:
        if project_id != self._selected_project_id:
            return
        self._apply_tasks(tasks)
        self._refresh_selected_task()

    def _apply_tasks(self, tasks: list[Task]) -> None:
        self._tasks_cache = list(tasks)
        self._status_counts = Counter(t.status for t in tasks)
        self._task_model.set_tasks(tasks)
        self.statsChanged.emit()

    def _on_task_modified(self, task: Any) -> None:
        if self._selected_project_id:
            self._task_controller.load_tasks(self._selected_project_id)

    def _on_task_deleted(self, task_id: int) -> None:
        if self._selected_task_id == task_id:
            self._selected_task_id = 0
            self._refresh_selected_task()
        if self._selected_project_id:
            self._task_controller.load_tasks(self._selected_project_id)

    def _on_bus_project_changed(self, **kwargs: Any) -> None:
        self.loadProjects()

    def _on_task_focus_requested(self, project_id: int = 0, task_id: int = 0, **kwargs: Any) -> None:
        if project_id > 0:
            self.selectProject(project_id)
        if task_id > 0:
            self.selectTask(task_id)

    # ── Diğer ViewModel'ler için tipli erişim (QML kullanmaz) ───────────────

    def current_project_id(self) -> int:
        return self._selected_project_id

    def cached_tasks(self) -> list[Task]:
        return self._tasks_cache

    # ── Public Slots ────────────────────────────────────────────────────────

    @Slot()
    def loadProjects(self) -> None:
        self._project_controller.load_projects()

    @Slot(int)
    def selectProject(self, project_id: int) -> None:
        if self._selected_project_id == project_id and self._loaded_tasks_project_id == project_id:
            return
        self._selected_project_id = project_id
        if project_id != 0:
            self._prefs.save_last_task_project_id(project_id)
        self._task_model.clear_overrides()
        self.selectedProjectChanged.emit(project_id)
        if project_id != 0:
            self._loaded_tasks_project_id = project_id
            self._task_controller.load_tasks(project_id)

    @Slot(int)
    def selectTask(self, task_id: int) -> None:
        self._selected_task_id = task_id
        self._refresh_selected_task()

    def _refresh_selected_task(self) -> None:
        self.selectedTaskChanged.emit()

    @Slot(int)
    def toggleTaskStatus(self, task_id: int) -> None:
        before = self._task_controller.get_task_sync(task_id)
        prev_status = before.status if before is not None else ""
        prev_order = before.order_index if before is not None else 0
        prev_blocked = before.blocked_reason if before is not None else None
        self._task_controller.toggle_status(task_id)
        after = self._task_controller.get_task_sync(task_id)
        if before is None or after is None or after.status == prev_status:
            return
        msg = (
            tr("task_completed_toast", "Görev tamamlandı")
            if after.status == "DONE"
            else tr("task_reopened_toast", "Görev yeniden açıldı")
        )
        self._event_bus.publish(
            "toast.show",
            message=msg,
            type_="success" if after.status == "DONE" else "info",
            duration=5000,
            action_label=tr("action_undo", "Geri Al"),
            on_action=lambda: self._undo_status_change(task_id, prev_status, prev_order, prev_blocked),
        )

    def _undo_status_change(
        self, task_id: int, prev_status: str, prev_order: int, prev_blocked: str | None
    ) -> None:
        if restore_task_status(self._task_controller, task_id, prev_status, prev_order, prev_blocked):
            self._event_bus.publish(
                "toast.show",
                message=tr("task_restored_toast", "İşlem geri alındı"),
                type_="info",
            )

    @Slot(int, int)
    def toggleChecklistItem(self, item_id: int, task_id: int) -> None:
        self._task_controller.toggle_checklist_item(item_id, task_id)

    @Slot(int, str)
    def addChecklistItem(self, task_id: int, text: str) -> None:
        if text.strip():
            self._task_controller.add_checklist_item(task_id, text.strip())

    @Slot(int, int)
    def deleteChecklistItem(self, item_id: int, task_id: int) -> None:
        self._task_controller.delete_checklist_item(item_id, task_id)

    @Slot(str)
    def quickAddTask(self, title: str) -> None:
        t = title.strip()
        if not t or self._selected_project_id == 0:
            return
        parent_id = self._selected_task_id if self._selected_task_id != 0 else None
        created = self._task_controller.create_task(
            self._selected_project_id,
            t,
            parent_task_id=parent_id,
        )
        if created is not None:
            self._event_bus.publish("toast.show", message="Görev oluşturuldu", type_="success")  # l10n: data

    @Slot(int, int, str)
    def moveTaskRelative(self, dragged_id: int, target_id: int, position: str) -> None:
        """Görev satırını hedef görevin önüne, arkasına veya alt görevi olarak taşır."""
        move = compute_relative_move(self._tasks_cache, dragged_id, target_id, position)
        if move is None:
            return
        new_parent_id, new_index = move
        if position == "into":
            self._task_model.expand_node(target_id)
        self._task_controller.move_task(dragged_id, new_parent_id, new_index)

    @Slot(int)
    def deleteTask(self, task_id: int) -> None:
        snapshots = snapshot_task_subtree(self._tasks_cache, task_id)
        if not snapshots:
            single = self._task_controller.get_task_sync(task_id)
            if single is not None:
                snapshots = snapshot_task_subtree([single], task_id)
        self._task_controller.delete_task(task_id)
        self._event_bus.publish(
            "toast.show",
            message=tr("task_deleted_toast", "Görev silindi"),
            type_="info",
            duration=5000,
            action_label=tr("action_undo", "Geri Al") if snapshots else "",
            on_action=(lambda: self._undo_delete(snapshots)) if snapshots else None,
        )

    def _undo_delete(self, snapshots: list[Any]) -> None:
        if restore_task_subtree(self._task_controller, snapshots):
            self._event_bus.publish(
                "toast.show",
                message=tr("task_restored_toast", "İşlem geri alındı"),
                type_="info",
            )

    @Slot(str)
    def setSearchQuery(self, query: str) -> None:
        self._task_model.setSearchQuery(query)

    @Slot(str)
    def setStatusFilter(self, status: str) -> None:
        self._task_model.setStatusFilter(status)

    @Slot(str)
    def setPriorityFilter(self, priority: str) -> None:
        self._task_model.setPriorityFilter(priority)

    @Slot(str)
    def setTypeFilter(self, task_type: str) -> None:
        self._task_model.setTypeFilter(task_type)

    # ── Kopyalama ve Çoğaltma İşlemleri ────────────────────────────────────

    @Slot(int)
    def copyTaskToClipboard(self, task_id: int) -> None:
        """Belirtilen görevi ve alt görevlerini metin (WBS) formatında panoya kopyalar."""
        t = next((x for x in self._tasks_cache if x.id == task_id), None)
        if not t:
            return

        lines = collect_task_copy_lines(self._tasks_cache, task_id)
        if lines:
            text = "\n".join(lines)
            clipboard = QGuiApplication.clipboard()
            if clipboard:
                clipboard.setText(text)
            self._event_bus.publish(
                "toast.show",
                message="Görev panoya kopyalandı",  # l10n: data
                type_="success",
            )

    @Slot(int)
    def duplicateTask(self, task_id: int) -> None:
        """Görevi aynı proje ve üst görev altına yeni bir kopya olarak çoğaltır."""
        t = next((x for x in self._tasks_cache if x.id == task_id), None)
        if not t:
            return

        new_title = f"{t.title} (Kopya)"  # l10n: data
        created = self._task_controller.create_task(
            t.project_id,
            new_title,
            parent_task_id=t.parent_task_id,
            description=t.description or "",
            status="TODO",
            priority=t.priority,
            task_type=t.task_type,
        )
        if created and t.checklist_items:
            for item in t.checklist_items:
                if item.text.strip():
                    self._task_controller.add_checklist_item(created.id, item.text.strip())

        self._event_bus.publish(
            "toast.show",
            message="Görev çoğaltıldı",  # l10n: data
            type_="success",
        )

