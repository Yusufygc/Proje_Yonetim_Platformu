"""Performans gerilemelerine karşı koruma testleri: gereksiz okuma, yükleme ve sorgu sayıları."""
from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QSize, QThreadPool
from PySide6.QtWidgets import QApplication
from sqlalchemy import event

from app.di_container import DIContainer
from core.managers.icon_manager import IconManager
from domain.models.task import Task
from infrastructure.database.db_manager import DatabaseManager
from infrastructure.repositories.task_repository import TaskRepository
from presentation.viewmodels.analytics_viewmodel import AnalyticsViewModel
from presentation.viewmodels.archive_viewmodel import ArchiveViewModel
from presentation.viewmodels.icon_provider import IconImageProvider
from presentation.viewmodels.idea_viewmodel import IdeaViewModel
from presentation.viewmodels.project_subitems_viewmodel import ProjectSubitemsViewModel
from presentation.viewmodels.project_viewmodel import ProjectViewModel
from presentation.viewmodels.task_list_model import TaskListModel
from presentation.viewmodels.task_viewmodel import TaskViewModel
from presentation.viewmodels.theme_bridge import ThemeBridge
from presentation.viewmodels.voice_bridge import VoiceBridge
from services.analytics_service import AnalyticsService


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


@pytest.fixture
def container(tmp_path: Path) -> DIContainer:
    DatabaseManager._instance = None
    DIContainer._instance = None
    db = DatabaseManager.instance(f"sqlite:///{tmp_path / 'perf.db'}")
    db.create_all_tables()
    built = DIContainer.instance()
    built.bootstrap()
    return built


def _settle() -> None:
    for _ in range(4):
        QThreadPool.globalInstance().waitForDone(3000)
        QCoreApplication.processEvents()


# ── ThemeBridge ─────────────────────────────────────────────────────────────


def test_is_dark_when_read_repeatedly_should_not_touch_settings(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    bridge = ThemeBridge(container.theme, container.prefs, parent=qapp)
    reads: list[int] = []
    original = container.prefs.theme.load_active_mode

    def _counting() -> str:
        reads.append(1)
        return original()

    monkeypatch.setattr(container.prefs.theme, "load_active_mode", _counting)

    for _ in range(50):
        assert isinstance(bridge.isDark, bool)

    assert len(reads) <= 1


def test_is_dark_when_theme_toggled_should_be_current_before_signal(
    qapp: QApplication, container: DIContainer
) -> None:
    bridge = ThemeBridge(container.theme, container.prefs, parent=qapp)
    before = bridge.isDark
    seen: list[bool] = []
    bridge.themeChanged.connect(lambda: seen.append(bridge.isDark))

    bridge.toggleTheme()
    after = bridge.isDark
    bridge.toggleTheme()

    assert after is not before
    assert seen[0] is after
    assert bridge.isDark is before


def test_is_dark_when_mode_changed_outside_bridge_should_follow(
    qapp: QApplication, container: DIContainer
) -> None:
    from presentation.viewmodels.settings_viewmodel import SettingsViewModel  # noqa: PLC0415

    bridge = ThemeBridge(container.theme, container.prefs, parent=qapp)
    settings = SettingsViewModel(container, parent=qapp)
    target = "light" if bridge.isDark else "dark"

    settings.setMode(target == "dark")

    assert bridge.isDark is (target == "dark")
    settings.setMode(target != "dark")


# ── WBS ağacı ve hiyerarşi ──────────────────────────────────────────────────


def _chain(length: int, project_id: int = 1, leaf_status: str = "TODO") -> list[Task]:
    """Her görevin bir öncekinin altında olduğu derin zincir üretir."""
    return [
        Task(
            id=index,
            project_id=project_id,
            parent_task_id=index - 1 if index > 1 else None,
            title=f"Görev {index}",
            status=leaf_status if index == length else "TODO",
            priority="MEDIUM",
            task_type="TASK",
            order_index=0,
        )
        for index in range(1, length + 1)
    ]


def test_set_tasks_when_chain_is_deep_should_match_each_task_once(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = TaskListModel()
    evaluations: list[int] = []
    original = model._matches_filters

    def _counting(task: Task) -> bool:
        evaluations.append(1)
        return original(task)

    monkeypatch.setattr(model, "_matches_filters", _counting)

    model.set_tasks(_chain(2000))

    assert model.rowCount() == 2000
    assert len(evaluations) == 2000
    assert model.data(model.index(2, 0), TaskListModel.WbsCodeRole) == "1.1.1"


def test_set_tasks_when_deep_subtree_done_should_stay_collapsed_and_open_on_search(
    qapp: QApplication,
) -> None:
    tasks = _chain(1500)
    for task in tasks:
        task.status = "DONE"
    tasks[-1].title = "İğne"
    model = TaskListModel()

    model.set_tasks(tasks)
    collapsed_rows = model.rowCount()
    assert model.is_node_expanded(1) is False
    model.setSearchQuery("iğne")

    assert collapsed_rows == 1
    assert model.rowCount() == 1500


def test_recalculate_hierarchy_when_chain_is_deep_should_derive_all_ancestors(
    container: DIContainer,
) -> None:
    project = container.services.project.create_project("Derin zincir")
    with container.db.session() as sess:
        sess.add_all(_chain(1500, project.id, leaf_status="DONE"))

    container.services.task.recalculate_hierarchy(project.id)

    statuses = [t.status for t in container.services.task.get_tasks(project.id)]
    assert statuses.count("IN_PROGRESS") == 1499
    assert statuses.count("DONE") == 1


def test_recalculate_progress_when_project_has_tasks_should_not_load_them(
    container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = container.services.project.create_project("İlerleme")
    container.services.task.create_task(project.id, "Biten", status="DONE")
    container.services.task.create_task(project.id, "Bekleyen")

    for _ in range(4):
        stages = container.services.stage.get_stages(project.id)
        active = next(s for s in stages if s.status == "ACTIVE")
        container.services.stage.complete_stage(active.id)

    def _forbidden(*_args: object) -> None:
        raise AssertionError("görevlerin tamamı yüklenmemeli")

    monkeypatch.setattr(TaskRepository, "get_by_project", _forbidden)

    updated = container.services.project.recalculate_progress(project.id)

    assert updated.progress_percent == 50


def test_checklist_count_subqueries_should_be_scoped_to_project() -> None:
    total, done = TaskRepository._checklist_count_subqueries(7)

    assert "tasks.project_id" in str(total)
    assert "tasks.project_id" in str(done)


# ── Yinelenen yükleme koruması ──────────────────────────────────────────────


def _count_calls(monkeypatch: pytest.MonkeyPatch, target: object, name: str) -> list[tuple[object, ...]]:
    """Metodu gerçek davranışı koruyarak sayan bir sarmalayıcıyla değiştirir."""
    calls: list[tuple[object, ...]] = []
    original = getattr(target, name)

    def _wrapper(*args: object, **kwargs: object) -> object:
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(target, name, _wrapper)
    return calls


def test_save_and_delete_project_should_reload_projects_once_each(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    viewmodel = ProjectViewModel(container, parent=qapp)
    _settle()
    loads = _count_calls(monkeypatch, container.project_controller, "load_projects")

    viewmodel.openCreateDialog()
    viewmodel.saveProject({"title": "Tek yükleme"})
    created = len(loads)
    _settle()
    project_id = viewmodel.selectedProjectId
    loads.clear()
    viewmodel.deleteProject(project_id)

    assert created == 1
    assert len(loads) == 1


def test_archive_and_restore_project_should_reload_projects_once_each(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = container.services.project.create_project("Arşiv turu")
    viewmodel = ProjectViewModel(container, parent=qapp)
    ArchiveViewModel(container, parent=qapp)
    _settle()
    loads = _count_calls(monkeypatch, container.project_controller, "load_projects")
    archive_loads = _count_calls(monkeypatch, container.project_controller, "load_archived_projects")

    viewmodel.archiveProject(project.id)
    archived = (len(loads), len(archive_loads))
    _settle()
    loads.clear()
    archive_loads.clear()
    viewmodel.restoreProject(project.id)

    assert archived == (1, 1)
    assert (len(loads), len(archive_loads)) == (1, 1)


def test_task_changes_should_reload_task_list_once(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = container.services.project.create_project("Tek görev yükü")
    viewmodel = TaskViewModel(container, parent=qapp)
    viewmodel.selectProject(project.id)
    _settle()
    loads = _count_calls(monkeypatch, container.task_controller, "load_tasks")

    viewmodel.quickAddTask("Bir")
    added = len(loads)
    _settle()
    task_id = viewmodel.cached_tasks()[0].id
    loads.clear()
    viewmodel.deleteTask(task_id)

    assert added == 1
    assert len(loads) == 1


def test_task_counts_when_tasks_loaded_should_reflect_statuses(
    qapp: QApplication, container: DIContainer
) -> None:
    project = container.services.project.create_project("Sayaçlar")
    for title, status in (("a", "DONE"), ("b", "IN_PROGRESS"), ("c", "BLOCKED"), ("d", "DONE")):
        container.services.task.create_task(project.id, title, status=status)
    viewmodel = TaskViewModel(container, parent=qapp)
    viewmodel.selectProject(project.id)
    _settle()

    counts = (viewmodel.completedTasks, viewmodel.inProgressTasks, viewmodel.blockedTasks)

    assert counts == (2, 1, 1)


def test_task_event_when_other_project_should_not_reload_selected_tasks(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    selected = container.services.project.create_project("Seçili")
    other = container.services.project.create_project("Diğer")
    viewmodel = ProjectViewModel(container, parent=qapp)
    viewmodel.selectProject(selected.id)
    _settle()
    task_loads = _count_calls(monkeypatch, container.task_controller, "load_tasks")

    container.task_controller.create_task(other.id, "Başka projede")

    assert task_loads == []


def test_idea_changes_should_reload_ideas_once(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    viewmodel = IdeaViewModel(container, parent=qapp)
    _settle()
    loads = _count_calls(monkeypatch, container.idea_controller, "load_ideas")

    container.idea_controller.create_idea("Fikir")
    created = len(loads)
    _settle()
    idea_id = viewmodel.selectedIdeaId
    loads.clear()
    viewmodel.deleteIdea(idea_id)

    assert created == 1
    assert len(loads) == 1


def test_archive_refresh_when_project_updated_should_reload_only_when_asked(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = container.services.project.create_project("Güncellenecek")
    viewmodel = ArchiveViewModel(container, parent=qapp)
    _settle()
    loads = _count_calls(monkeypatch, container.project_controller, "load_archived_projects")

    viewmodel.refreshIfDirty()
    before = len(loads)
    container.project_controller.update_project(project.id, title="Yeni ad")
    after_update = len(loads)
    viewmodel.refreshIfDirty()
    viewmodel.refreshIfDirty()

    assert (before, after_update, len(loads)) == (0, 0, 1)


def test_note_created_should_reload_only_notes(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = container.services.project.create_project("Alt kayıt")
    projects = ProjectViewModel(container, parent=qapp)
    subitems = ProjectSubitemsViewModel(container, projects, parent=qapp)
    projects.selectProject(project.id)
    _settle()
    notes = _count_calls(monkeypatch, container.note_controller, "load_project_notes")
    decisions = _count_calls(monkeypatch, container.decision_controller, "load_project_decisions")
    resources = _count_calls(monkeypatch, container.resource_controller, "load_project_resources")
    activity = _count_calls(monkeypatch, container.project_controller, "load_activity_logs")
    outputs = _count_calls(monkeypatch, container.project_controller, "load_attachments")

    subitems.createNote("Not", "İçerik")

    assert [len(c) for c in (notes, decisions, resources, activity, outputs)] == [1, 0, 0, 0, 0]


# ── Analitik: görünmeyen sayfa sorgu çalıştırmaz ────────────────────────────


def test_analytics_task_event_when_page_hidden_should_defer_until_activated(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    viewmodel = AnalyticsViewModel(container, parent=qapp)
    _settle()
    project = container.services.project.create_project("Analitik")
    loads = _count_calls(monkeypatch, container.analytics_controller, "load_analytics")

    container.task_controller.create_task(project.id, "Gizliyken")
    hidden = len(loads)
    viewmodel.setActive(True)
    activated = len(loads)
    container.task_controller.create_task(project.id, "Görünürken")
    visible = len(loads)
    viewmodel.setActive(False)
    viewmodel.setActive(True)
    _settle()

    assert (hidden, activated, visible, len(loads)) == (0, 1, 2, 2)


# ── İkon önbellekleri ───────────────────────────────────────────────────────


def test_get_svg_content_when_color_changes_should_read_file_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "dot.svg").write_text('<svg fill="currentColor"/>', encoding="utf-8")
    manager = IconManager(tmp_path)
    reads = _count_calls(monkeypatch, Path, "read_text")

    first = manager.get_svg_content("dot", "#111111")
    second = manager.get_svg_content("dot", "#222222")

    assert ('fill="#111111"' in first, 'fill="#222222"' in second, len(reads)) == (True, True, 1)


def test_request_pixmap_should_cache_per_size_within_limit_and_clear(
    qapp: QApplication, container: DIContainer
) -> None:
    provider = IconImageProvider(container.icons)
    small = provider.requestPixmap("plus?color=%23ffffff", QSize(), QSize(16, 16))
    large = provider.requestPixmap("plus?color=%23ffffff", QSize(), QSize(48, 48))
    for index in range(600):
        provider.requestPixmap(f"plus?color=%23{index:06x}", QSize(), QSize(16, 16))
    bounded = len(provider._cache)
    provider.clear_cache()

    assert (small.width(), large.width()) == (16, 48)
    assert bounded == 512
    assert len(provider._cache) == 0


# ── Ses modeli boşta kalınca bırakılır ──────────────────────────────────────


def test_unload_when_model_loaded_should_release_it(container: DIContainer) -> None:
    service = container.speech_service
    service._model = object()

    service.unload()

    assert service.is_loaded() is False


def test_voice_bridge_when_idle_for_ten_minutes_should_unload_model(
    qapp: QApplication, container: DIContainer
) -> None:
    bridge = VoiceBridge(container, parent=qapp)
    service = container.speech_service
    service._model = object()

    bridge._on_finished()
    armed = (bridge._idle_timer.isActive(), bridge._idle_timer.interval(), bridge._idle_timer.isSingleShot())
    bridge._idle_timer.timeout.emit()
    loaded = service.is_loaded()
    bridge.shutdown()

    assert armed == (True, 600_000, True)
    assert loaded is False
    assert bridge._idle_timer.isActive() is False


def test_voice_bridge_when_listening_starts_should_cancel_idle_unload(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workers.transcription_worker import TranscriptionWorker  # noqa: PLC0415

    monkeypatch.setattr(TranscriptionWorker, "start", lambda _self: None)
    bridge = VoiceBridge(container, parent=qapp)
    bridge._on_finished()

    bridge.startListening()

    assert bridge._idle_timer.isActive() is False


# ── Analitik sorgu sayısı ───────────────────────────────────────────────────


def test_get_analytics_should_not_repeat_queries_and_keep_figures(container: DIContainer) -> None:
    project = container.services.project.create_project("Sorgu sayımı")
    tasks = container.services.task
    done = tasks.create_task(project.id, "Biten")
    tasks.create_task(project.id, "Açık")
    cancelled = tasks.create_task(project.id, "İptal")
    tasks.update_task(done.id, status="DONE")
    tasks.update_task(cancelled.id, status="CANCELLED")
    statements: list[str] = []

    def _record(_conn: object, _cursor: object, statement: str, *_rest: object) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(container.db.engine, "before_cursor_execute", _record)
    result = AnalyticsService(container.db).get_analytics("weekly", None)
    event.remove(container.db.engine, "before_cursor_execute", _record)

    assert len(statements) == 10
    assert result["kpis"]["total_completed"] == 1
    assert result["kpis"]["completion_rate"] == 50.0
    assert result["kpis"]["completed_delta"] == 1
    assert sum(value for _label, value in result["time_series"]) == 1
    assert sum(row[2] for row in result["flow_series"]) == 1
    assert sum(row[1] for row in result["flow_series"]) == 3
