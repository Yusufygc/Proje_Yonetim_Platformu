"""QML Proje Yönetimi ViewModel'i (ProjectViewModel)."""
from __future__ import annotations

import logging
from typing import Any, Optional

from PySide6.QtCore import Property, QObject, Signal, Slot

from app.di_container import DIContainer
from controllers.project_controller import ProjectController
from controllers.stage_controller import StageController
from core.events.app_events import NEW_PROJECT_REQUESTED, PROJECT_DETAIL_REQUESTED
from core.events.event_bus import EventBus
from domain.models.project import Project
from domain.models.project_stage import ProjectStage
from presentation.viewmodels.error_reporting import forward_errors_to_toast
from presentation.viewmodels.project_list_model import ProjectListModel
from presentation.viewmodels.qt_properties import variant_list_property, variant_map_property
from services.stage_service import resolve_project_progress

logger = logging.getLogger(__name__)


def _flatten_project_tasks(tasks: list[Any]) -> list[dict[str, Any]]:
    """Görevleri WBS ağaç sırasıyla (DFS) düzleştirip seviye ve kod ekler."""
    if not tasks:
        return []
    known_ids = {t.id for t in tasks}
    children_by_parent: dict[int, list[Any]] = {}
    for task in tasks:
        parent_id = task.parent_task_id if task.parent_task_id in known_ids else 0
        children_by_parent.setdefault(parent_id or 0, []).append(task)
    for siblings in children_by_parent.values():
        siblings.sort(key=lambda t: (getattr(t, "order_index", 0) or 0, t.id))

    result: list[dict[str, Any]] = []
    _walk_task_tree(children_by_parent, 0, "", 0, result)
    return result


def _walk_task_tree(
    children_by_parent: dict[int, list[Any]],
    parent_id: int,
    prefix: str,
    level: int,
    out: list[dict[str, Any]],
) -> None:
    """Özyinelemeli olarak kardeş görevleri WBS kodu ve girinti seviyesiyle ekler."""
    for idx, task in enumerate(children_by_parent.get(parent_id, []), start=1):
        code = f"{prefix}.{idx}" if prefix else str(idx)
        status = str(getattr(task.status, "value", task.status))
        has_children = bool(children_by_parent.get(task.id))
        out.append({
            "id": task.id,
            "title": task.title,
            "status": status,
            "priority": str(getattr(task.priority, "value", task.priority)),
            "is_done": status == "DONE",
            "parent_id": task.parent_task_id or 0,
            "level": level,
            "wbs_code": code,
            "has_children": has_children,
            "due_date": task.due_date.strftime("%d.%m.%Y") if task.due_date else "",
        })
        if has_children:
            _walk_task_tree(children_by_parent, task.id, code, level + 1, out)


def _summarize_tasks(tasks: list[dict[str, Any]]) -> dict[str, int]:
    """Seçili proje görevlerinden özet durum sayılarını üretir."""
    summary = {"total": len(tasks), "done": 0, "in_progress": 0, "blocked": 0, "todo": 0}
    for task in tasks:
        status = task.get("status", "TODO")
        if status == "DONE":
            summary["done"] += 1
        elif status == "IN_PROGRESS":
            summary["in_progress"] += 1
        elif status == "BLOCKED":
            summary["blocked"] += 1
        elif status != "CANCELLED":
            summary["todo"] += 1
    return summary


class ProjectViewModel(QObject):
    """QML Projeler ekranı ve detay paneli için iş mantığı ve reaktif state köprüsü."""

    selectedProjectChanged = Signal()
    stagesChanged = Signal()
    tasksChanged = Signal()
    dialogStateChanged = Signal()

    def __init__(
        self,
        di: DIContainer,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent=parent)
        self._controller: ProjectController = di.project_controller
        self._stage_controller: StageController = di.stage_controller
        self._task_controller = di.task_controller
        self._event_bus: EventBus = di.event_bus
        self._model = ProjectListModel(parent=self)

        self._selected_project_id: int = 0
        self._selected_project_data: dict[str, Any] = {}
        self._stages_data: list[dict[str, Any]] = []
        self._tasks_data: list[dict[str, Any]] = []

        self._dialog_open: bool = False
        self._dialog_mode: str = "create"  # "create" veya "edit"
        self._dialog_project_id: int = 0

        self._connect_signals()
        self._subscribe_events()
        self.loadProjects()

    def _connect_signals(self) -> None:
        self._controller.projects_loaded.connect(self._on_projects_loaded)
        # Oluşturma/silme/arşivleme listeyi EventBus üzerinden yeniler; güncelleme yalnızca sinyalle gelir.
        self._controller.project_updated.connect(self._on_project_updated)
        # project_controller hatalarını ArchiveViewModel zaten toast'a çeviriyor; çift bildirim olmasın.
        forward_errors_to_toast(self._event_bus, self._stage_controller)
        self._stage_controller.stages_loaded.connect(self._on_stages_loaded)
        self._stage_controller.stage_updated.connect(self._on_stage_updated)
        self._task_controller.tasks_loaded.connect(self._on_tasks_loaded)

    def _subscribe_events(self) -> None:
        self._event_bus.subscribe(NEW_PROJECT_REQUESTED, self._on_new_project_requested)
        self._event_bus.subscribe(PROJECT_DETAIL_REQUESTED, self._on_detail_requested)
        for evt in ("project.created", "project.archived", "project.restored", "project.deleted", "idea.converted"):
            self._event_bus.subscribe(evt, self._on_project_list_changed)
        for evt in ("task.created", "task.updated", "task.completed", "task.reopened", "task.deleted", "task.moved"):
            self._event_bus.subscribe(evt, self._on_task_event)

    def _on_project_list_changed(self, **_kw: Any) -> None:
        self.loadProjects()

    def _on_new_project_requested(self, **_kw: Any) -> None:
        self.openCreateDialog()

    def _on_detail_requested(self, project_id: int, **_kw: Any) -> None:
        self.selectProject(project_id)

    @Property(QObject, constant=True)
    def model(self) -> ProjectListModel:
        return self._model

    @Property(int, notify=selectedProjectChanged)
    def selectedProjectId(self) -> int:
        return self._selected_project_id

    def current_project_id(self) -> int:
        """Python tarafı için tipli erişim; QML `selectedProjectId` kullanır."""
        return self._selected_project_id

    @variant_map_property(notify=selectedProjectChanged)
    def selectedProject(self) -> dict[str, Any]:
        return self._selected_project_data

    @variant_list_property(notify=stagesChanged)
    def selectedStages(self) -> list[dict[str, Any]]:
        return self._stages_data

    @variant_list_property(notify=tasksChanged)
    def selectedTasks(self) -> list[dict[str, Any]]:
        return self._tasks_data

    @variant_map_property(notify=tasksChanged)
    def selectedTaskSummary(self) -> dict[str, int]:
        return _summarize_tasks(self._tasks_data)

    @Property(bool, notify=dialogStateChanged)
    def isDialogOpen(self) -> bool:
        return self._dialog_open

    @Property(str, notify=dialogStateChanged)
    def dialogMode(self) -> str:
        return self._dialog_mode

    @Slot()
    def loadProjects(self) -> None:
        self._controller.load_projects(include_archived=False)

    def _on_projects_loaded(self, projects: list[Project]) -> None:
        self._model.set_projects(projects)
        if not projects:
            if self._selected_project_id != 0 and not self._is_selected_still_active():
                self._selected_project_id = 0
                self._clear_selected_details()
            return
        ids = {p.id for p in projects}
        if self._selected_project_id == 0:
            self.selectProject(projects[0].id)
            return
        if self._selected_project_id not in ids:
            if not self._is_selected_still_active():
                self.selectProject(projects[0].id)
            return
        self._refresh_selected_project()

    def _is_selected_still_active(self) -> bool:
        """Eski bir yükleme sonucunun geçerli seçili projeyi yanlışlıkla sıfırlamasını önler."""
        proj = self._controller.get_project_sync(self._selected_project_id)
        return proj is not None and not bool(proj.is_archived)

    def _clear_selected_details(self) -> None:
        self._selected_project_data = {}
        self._stages_data = []
        self._tasks_data = []
        self.selectedProjectChanged.emit()
        self.stagesChanged.emit()
        self.tasksChanged.emit()

    @Slot(int)
    def selectProject(self, project_id: int) -> None:
        self._selected_project_id = project_id
        self._refresh_selected_project()
        self._stage_controller.load_stages(project_id)
        self._request_tasks()

    def _refresh_selected_project(self) -> None:
        proj = self._controller.get_project_sync(self._selected_project_id) if self._selected_project_id else None
        self._selected_project_data = self._project_to_dict(proj) if proj else {}
        self.selectedProjectChanged.emit()

    def _project_to_dict(self, p: Project) -> dict[str, Any]:
        return {
            "id": p.id,
            "title": p.title,
            "description": p.short_description or "",
            "status": str(getattr(p.status, "value", p.status)),
            "priority": str(getattr(p.priority, "value", p.priority)),
            "health": str(getattr(p.health, "value", p.health)),
            "progress": resolve_project_progress(p),
            "project_type": p.project_type or "",
            "target_date": p.completed_at.strftime("%d.%m.%Y") if p.completed_at else "",
            "start_date": p.start_date.strftime("%d.%m.%Y") if p.start_date else "",
            "target_audience": p.target_outcome or "",
            "problem_statement": p.problem_statement or "",
            "github_repo": p.github_url or "",
            "local_path": p.docs_url or "",
            "is_archived": bool(p.is_archived),
        }

    def _on_stages_loaded(self, stages: list[ProjectStage]) -> None:
        self._stages_data = [
            {"id": s.id, "name": s.name, "status": str(getattr(s.status, "value", s.status)),
             "order_index": s.order_index, "color": s.color or "#6366F1"}
            for s in stages
        ]
        self.stagesChanged.emit()

    def _reload_current_stages(self) -> None:
        if self._selected_project_id != 0:
            self._stage_controller.load_stages(self._selected_project_id)

    def _on_stage_updated(self, _stage: Any = None) -> None:
        self._reload_current_stages()
        self._refresh_selected_project()
        self.loadProjects()

    def _on_task_event(self, project_id: int | None = None, **_kw: Any) -> None:
        # Silme olayı proje kimliği taşımaz; o durumda seçili proje etkilenmiş sayılır.
        if self._selected_project_id != 0 and project_id in (None, self._selected_project_id):
            self._request_tasks()
        # Seçili projenin ayrıntıları da liste yüklenince yenilenir.
        self.loadProjects()

    def _request_tasks(self) -> None:
        if self._selected_project_id == 0:
            self._on_tasks_loaded(0, [])
            return
        self._task_controller.load_tasks(self._selected_project_id)

    def _on_tasks_loaded(self, project_id: int, tasks: list[Any]) -> None:
        if project_id != self._selected_project_id:
            return
        self._tasks_data = _flatten_project_tasks(tasks)
        self.tasksChanged.emit()

    @Slot(int)
    def toggleTaskStatus(self, task_id: int) -> None:
        self._task_controller.toggle_status(task_id)

    @Slot(str)
    def addTask(self, title: str) -> None:
        if self._selected_project_id != 0 and title.strip():
            self._task_controller.create_task(self._selected_project_id, title.strip())

    @Slot(int)
    def deleteTask(self, task_id: int) -> None:
        self._task_controller.delete_task(task_id)

    @Slot(int)
    def completeStage(self, stage_id: int) -> None:
        self._stage_controller.complete_stage(stage_id)

    @Slot(int)
    def activateStage(self, stage_id: int) -> None:
        self._stage_controller.activate_stage(stage_id)

    @Slot()
    def openCreateDialog(self) -> None:
        self._dialog_mode, self._dialog_project_id, self._dialog_open = "create", 0, True
        self.dialogStateChanged.emit()

    @Slot(int)
    def openEditDialog(self, project_id: int) -> None:
        self._dialog_mode, self._dialog_project_id, self._dialog_open = "edit", project_id, True
        self.dialogStateChanged.emit()

    @Slot()
    def closeDialog(self) -> None:
        self._dialog_open = False
        self.dialogStateChanged.emit()

    @Slot("QVariantMap")
    def saveProject(self, data: dict[str, Any]) -> None:
        title = data.get("title", "").strip()
        if not title:
            self._event_bus.publish("toast.show", message="Proje başlığı boş olamaz", type_="danger")  # l10n: data
            return

        fields = self._form_fields(data)
        is_edit = self._dialog_mode == "edit" and self._dialog_project_id != 0
        if is_edit:
            saved = self._controller.update_project(self._dialog_project_id, title=title, **fields)
        else:
            saved = self._controller.create_project(title=title, **fields)
        # Hata toast'ı controller sinyalinden gelir; diyalog açık kalır ki girilenler kaybolmasın.
        if not saved:
            return
        message = "Proje güncellendi" if is_edit else "Proje oluşturuldu"  # l10n: data
        self._event_bus.publish("toast.show", message=message, type_="success")
        self.closeDialog()

    @staticmethod
    def _form_fields(data: dict[str, Any]) -> dict[str, Any]:
        """Diyalog alanlarını servisin beklediği proje alanlarına eşler."""
        return {
            "short_description": data.get("description", ""),
            "status": data.get("status", "PLANNED"),
            "priority": data.get("priority", "MEDIUM"),
            "health": data.get("health", "GOOD"),
            "project_type": data.get("project_type", ""),
            "target_outcome": data.get("target_audience", ""),
            "problem_statement": data.get("problem_statement", ""),
            "github_url": data.get("github_repo", ""),
            "docs_url": data.get("local_path", ""),
        }

    @Slot(int)
    def deleteProject(self, project_id: int) -> None:
        self._controller.delete_project(project_id)
        if self._selected_project_id == project_id:
            self._selected_project_id = 0
            self._refresh_selected_project()
        self._event_bus.publish("toast.show", message="Proje silindi", type_="info")  # l10n: data

    @Slot(int)
    def archiveProject(self, project_id: int) -> None:
        if not self._controller.archive_project(project_id):
            return
        if self._selected_project_id == project_id:
            self._selected_project_id = 0
            self._clear_selected_details()

    @Slot(int)
    def restoreProject(self, project_id: int) -> None:
        self._controller.restore_archived_project(project_id)

    def _on_project_updated(self, proj: Project) -> None:
        self.loadProjects()
        if self._selected_project_id == proj.id:
            self._refresh_selected_project()
