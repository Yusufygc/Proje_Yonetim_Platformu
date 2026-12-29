"""QML Köprüleri (Theme, I18n, Navigation, Project, Dashboard) Birim Testleri."""
from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.platform == "win32":
    _python_base = Path(sys.executable).parent
    _qt_dll_dirs = [
        _python_base / "Library" / "bin",
        _python_base / "Library" / "lib" / "qt6" / "bin",
        _python_base / "Library" / "plugins",
    ]
    for _d in _qt_dll_dirs:
        if _d.exists():
            os.environ["PATH"] = str(_d) + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(_d))
                except OSError:
                    pass

import pytest
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

from app.di_container import DIContainer
from domain.models.idea import Idea
from domain.models.memo import Memo
from domain.models.project import Project
from domain.models.task import Task
from infrastructure.database.db_manager import DatabaseManager
from presentation.modules import setup_modules
from presentation.viewmodels.analytics_viewmodel import AnalyticsViewModel
from presentation.viewmodels.archive_viewmodel import ArchiveViewModel
from presentation.viewmodels.dashboard_viewmodel import DashboardViewModel
from presentation.viewmodels.i18n_bridge import I18nBridge
from presentation.viewmodels.icon_provider import IconImageProvider
from presentation.viewmodels.idea_dialog_viewmodel import IdeaDialogViewModel
from presentation.viewmodels.idea_list_model import IdeaListModel
from presentation.viewmodels.idea_viewmodel import IdeaViewModel
from presentation.viewmodels.memo_list_model import MemoListModel
from presentation.viewmodels.memo_viewmodel import MemoViewModel
from presentation.viewmodels.navigation_bridge import NavigationBridge
from presentation.viewmodels.project_list_model import ProjectListModel
from presentation.viewmodels.project_subitems_viewmodel import ProjectSubitemsViewModel
from presentation.viewmodels.project_viewmodel import ProjectViewModel
from presentation.viewmodels.search_viewmodel import SearchViewModel
from presentation.viewmodels.settings_viewmodel import SettingsViewModel
from presentation.viewmodels.task_dialog_viewmodel import TaskDialogViewModel
from presentation.viewmodels.task_list_model import TaskListModel
from presentation.viewmodels.task_viewmodel import TaskViewModel
from presentation.viewmodels.theme_bridge import ThemeBridge
from presentation.viewmodels.update_viewmodel import UpdateViewModel
from presentation.viewmodels.voice_bridge import VoiceBridge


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
    db_file = tmp_path / "test_qml.db"
    db = DatabaseManager.instance(f"sqlite:///{db_file}")
    db.create_all_tables()
    c = DIContainer.instance()
    c.bootstrap()
    return c


def test_theme_bridge_properties_and_toggle(qapp: QApplication, container: DIContainer) -> None:
    bridge = ThemeBridge(container.theme, container.prefs, parent=qapp)
    assert isinstance(bridge.currentTheme, str) and len(bridge.currentTheme) > 0
    assert isinstance(bridge.isDark, bool)
    assert bridge.background.startswith("#")
    assert bridge.surface.startswith("#")
    assert bridge.surfaceAlt.startswith("#")
    assert bridge.hoverOverlay.startswith("#")

    initial_dark = bridge.isDark
    bridge.toggleTheme()
    assert bridge.isDark != initial_dark
    assert bridge.surfaceAlt.startswith("#")
    assert bridge.hoverOverlay.startswith("#")
    bridge.toggleTheme()
    assert bridge.isDark == initial_dark


def test_i18n_bridge_translation_and_language_switch(qapp: QApplication, container: DIContainer) -> None:
    bridge = I18nBridge(container.strings, parent=qapp)
    assert bridge.currentLanguage in ("tr", "en")
    translated = bridge.tr("app_name", "Varsayilan")
    assert translated != ""

    bridge.setLanguage("en")
    assert bridge.currentLanguage == "en"
    bridge.setLanguage("tr")
    assert bridge.currentLanguage == "tr"


def test_navigation_bridge_routing_and_sidebar_toggle(qapp: QApplication, container: DIContainer) -> None:
    setup_modules(container)
    container.prefs.save_sidebar_collapsed(True)
    bridge = NavigationBridge(container.prefs, container.event_bus, parent=qapp)

    assert bridge.sidebarCollapsed is False
    assert bridge.currentPage == "dashboard"
    bridge.navigateTo("projects")
    assert bridge.currentPage == "projects"

    initial_collapsed = bridge.sidebarCollapsed
    bridge.toggleSidebar()
    assert bridge.sidebarCollapsed != initial_collapsed
    bridge.toggleSidebar()
    assert bridge.sidebarCollapsed == initial_collapsed

    assert len(bridge.modules) >= 10
    keys = [m["page_key"] for m in bridge.modules]
    assert "dashboard" in keys
    assert "projects" in keys
    assert "tasks" in keys
    assert "guide" in keys


def test_navigation_bridge_toast_event_handling(qapp: QApplication, container: DIContainer) -> None:
    bridge = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    received_toast: list[tuple[str, str, int]] = []

    def _on_toast(msg: str, t_type: str, duration: int) -> None:
        received_toast.append((msg, t_type, duration))

    bridge.toastRequested.connect(_on_toast)
    bridge.showToast("Test bildirim", "success", 2000)

    assert len(received_toast) == 1
    assert received_toast[0][0] == "Test bildirim"
    assert received_toast[0][1] == "success"
    assert received_toast[0][2] == 2000


def test_project_list_model_and_filters(qapp: QApplication) -> None:
    model = ProjectListModel(parent=qapp)
    p1 = Project(id=1, title="Alpha Projesi", short_description="Test aciklama", project_type="Yazilim")
    p2 = Project(id=2, title="Beta Projesi", short_description="Diger proje", project_type="Egitim")
    model.set_projects([p1, p2])

    assert model.rowCount() == 2
    model.setSearchQuery("Alpha")
    assert model.rowCount() == 1
    model.setSearchQuery("")
    assert model.rowCount() == 2

    model.setStatusFilter("COMPLETED")
    assert model.rowCount() == 0
    model.setStatusFilter("ALL")
    assert model.rowCount() == 2


def test_project_viewmodel_crud_and_dialog_state(qapp: QApplication, container: DIContainer) -> None:
    pvm = ProjectViewModel(container, parent=qapp)
    assert not pvm.isDialogOpen

    pvm.openCreateDialog()
    assert pvm.isDialogOpen
    assert pvm.dialogMode == "create"
    pvm.closeDialog()
    assert not pvm.isDialogOpen

    # Proje Kaydetme testi
    test_title = f"Test QML Projesi {os.getpid()}"
    pvm.openCreateDialog()
    pvm.saveProject({
        "title": test_title,
        "description": "Otomatik birim testi aciklamasi",
        "status": "ACTIVE",
        "priority": "HIGH",
    })
    from PySide6.QtCore import QThreadPool
    QThreadPool.globalInstance().waitForDone(2000)

    # Listede mevcut mu kontrol et
    proj = next((p for p in container.project_controller._service.get_all_projects() if p.title == test_title), None)
    assert proj is not None
    pvm.selectProject(proj.id)
    assert pvm.selectedProjectId == proj.id
    assert pvm.selectedProject.get("title") == test_title
    pvm.deleteProject(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)


def test_project_viewmodel_add_output_when_title_given_should_list_it_by_caption(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Çıktı projesi")
    pvm = ProjectViewModel(container, parent=qapp)
    subitems = ProjectSubitemsViewModel(container, pvm, parent=qapp)
    pvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)

    subitems.addOutput("Sürüm notları", "C:/docs/notes.md")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert [o["title"] for o in subitems.selectedOutputs] == ["Sürüm notları"]
    assert subitems.selectedOutputs[0]["file_path"] == "C:/docs/notes.md"


def test_project_viewmodel_update_note_when_edited_should_reload_notes(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Not projesi")
    pvm = ProjectViewModel(container, parent=qapp)
    subitems = ProjectSubitemsViewModel(container, pvm, parent=qapp)
    pvm.selectProject(project.id)
    subitems.createNote("Eski başlık", "İçerik")
    for _ in range(2):
        QThreadPool.globalInstance().waitForDone(2000)
        qapp.processEvents()
    note_id = subitems.selectedNotes[0]["id"]

    subitems.updateNote(note_id, "Yeni başlık", "Yeni içerik")
    for _ in range(2):
        QThreadPool.globalInstance().waitForDone(2000)
        qapp.processEvents()

    assert [(n["title"], n["body"]) for n in subitems.selectedNotes] == [("Yeni başlık", "Yeni içerik")]


def test_dashboard_viewmodel_stats(qapp: QApplication, container: DIContainer) -> None:
    dvm = DashboardViewModel(container.dashboard_controller, parent=qapp)
    assert isinstance(dvm.activeProjects, int)
    assert isinstance(dvm.totalTasks, int)
    assert isinstance(dvm.openTasks, int)


def test_dashboard_viewmodel_when_data_exists_should_expose_task_and_idea_titles(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Pano projesi")
    container.services.task.create_task(project.id, "Acil görev", priority="CRITICAL")
    container.services.idea.create_idea("Pano fikri", problem="Sorun")

    dvm = DashboardViewModel(container.dashboard_controller, parent=qapp)
    QThreadPool.globalInstance().waitForDone(3000)
    qapp.processEvents()

    assert [t["title"] for t in dvm.highPriorityTasks] == ["Acil görev"]
    assert dvm.highPriorityTasks[0]["project_id"] == project.id
    idea = dvm.recentIdeas[0]
    assert idea["title"] == "Pano fikri"
    assert idea["created_at"] != ""


def test_task_list_model_wbs_hierarchy_and_collapse(qapp: QApplication) -> None:
    model = TaskListModel(parent=qapp)
    t1 = Task(id=1, project_id=1, parent_task_id=None, order_index=0, title="Ana Görev 1", status="TODO", priority="HIGH", task_type="TASK")
    t2 = Task(id=2, project_id=1, parent_task_id=1, order_index=0, title="Alt Görev 1.1", status="IN_PROGRESS", priority="MEDIUM", task_type="TASK")
    t3 = Task(id=3, project_id=1, parent_task_id=2, order_index=0, title="Alt Görev 1.1.1", status="DONE", priority="LOW", task_type="BUG")
    t4 = Task(id=4, project_id=1, parent_task_id=None, order_index=1, title="Ana Görev 2", status="WAITING", priority="CRITICAL", task_type="RESEARCH")
    model.set_tasks([t1, t2, t3, t4])

    assert model.rowCount() == 4
    idx0 = model.index(0, 0)
    idx1 = model.index(1, 0)
    idx2 = model.index(2, 0)
    idx3 = model.index(3, 0)
    assert model.data(idx0, TaskListModel.WbsCodeRole) == "1"
    assert model.data(idx1, TaskListModel.WbsCodeRole) == "1.1"
    assert model.data(idx2, TaskListModel.WbsCodeRole) == "1.1.1"
    assert model.data(idx3, TaskListModel.WbsCodeRole) == "2"

    # Daraltma
    model.toggleExpanded(1)
    assert model.rowCount() == 2

    # Tekrar açma
    model.toggleExpanded(1)
    assert model.rowCount() == 4

    # Filtreleme
    model.setSearchQuery("1.1.1")
    assert model.rowCount() == 3
    model.setSearchQuery("")
    assert model.rowCount() == 4

    # Tamamlanmış alt görev ağacı testi: kendisi dahil tüm alt görevler DONE ise kapalı kalmalı
    t1_done = Task(id=10, project_id=1, parent_task_id=None, order_index=0, title="Biten Ana Görev", status="DONE", priority="HIGH", task_type="TASK")
    t11_done = Task(id=11, project_id=1, parent_task_id=10, order_index=0, title="Biten Alt Görev 1", status="DONE", priority="MEDIUM", task_type="TASK")
    t12_done = Task(id=12, project_id=1, parent_task_id=10, order_index=1, title="Biten Alt Görev 2", status="DONE", priority="LOW", task_type="TASK")
    t20_active = Task(id=20, project_id=1, parent_task_id=None, order_index=1, title="Aktif Ana Görev", status="IN_PROGRESS", priority="MEDIUM", task_type="TASK")

    model.set_tasks([t1_done, t11_done, t12_done, t20_active])
    # Biten dal varsayılan olarak kapalı olmalı: t1_done ve t20_active görünür (2 satır)
    assert model.rowCount() == 2
    # Kullanıcı elle açmak isterse açılabilmeli
    model.toggleExpanded(10)
    assert model.rowCount() == 4
    # Tekrar basarsa kapanmalı
    model.toggleExpanded(10)
    assert model.rowCount() == 2


def test_task_viewmodel_crud_and_dialog_state(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    proj = container.project_controller._service.create_project("Görev Test Projesi")
    tvm = TaskViewModel(container, parent=qapp)
    dialog = TaskDialogViewModel(container, tvm, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)

    tvm.selectProject(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)

    assert not dialog.isDialogOpen
    dialog.openCreateDialog()
    assert dialog.isDialogOpen
    assert dialog.dialogMode == "create"

    task_title = f"Test Görev {os.getpid()}"
    dialog.saveTask({
        "title": task_title,
        "description": "Görev açıklaması",
        "status": "TODO",
        "priority": "HIGH",
        "task_type": "TASK",
        "checklist_items": ["Adım 1", "Adım 2"],
    })
    QThreadPool.globalInstance().waitForDone(2000)

    tasks = container.task_controller._service.get_tasks(proj.id)
    created_task = next((t for t in tasks if t.title == task_title), None)
    assert created_task is not None
    assert len(created_task.checklist_items) == 2

    tvm.toggleTaskStatus(created_task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    updated_task = container.task_controller._service.get_task(created_task.id)
    assert updated_task is not None
    assert updated_task.status != "TODO"

    chk_id = created_task.checklist_items[0].id
    tvm.toggleChecklistItem(chk_id, created_task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Panoya kopyalama testi
    tvm.copyTaskToClipboard(created_task.id)
    clipboard_text = qapp.clipboard().text()
    assert task_title in clipboard_text
    assert "Adım 1" in clipboard_text

    # Görevi çoğaltma (Duplicate) testi
    tvm.duplicateTask(created_task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    tasks_after_dup = container.task_controller._service.get_tasks(proj.id)
    duplicated_task = next((t for t in tasks_after_dup if t.title == f"{task_title} (Kopya)"), None)
    assert duplicated_task is not None
    assert len(duplicated_task.checklist_items) == 2

    tvm.deleteTask(created_task.id)
    tvm.deleteTask(duplicated_task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert container.task_controller.get_task_sync(created_task.id) is None
    assert container.task_controller.get_task_sync(duplicated_task.id) is None


def test_collect_task_copy_lines_when_tree_has_checklist_should_indent_children() -> None:
    from domain.models.checklist_item import ChecklistItem
    from presentation.viewmodels.task_clipboard import collect_task_copy_lines

    root = Task(id=1, project_id=1, parent_task_id=None, order_index=0, title="Ana", status="TODO", priority="LOW", task_type="TASK")
    child = Task(id=2, project_id=1, parent_task_id=1, order_index=0, title="Alt", status="DONE", priority="LOW", task_type="TASK")
    root.checklist_items = [ChecklistItem(task_id=1, text="Madde", is_done=True)]
    child.checklist_items = []

    assert collect_task_copy_lines([root, child], 1) == ["[TODO] Ana", "  [x] Madde", "  [DONE] Alt"]
    assert collect_task_copy_lines([root, child], 99) == []


def test_task_dialog_viewmodel_when_parent_saved_with_auto_status_should_keep_derived_status(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Otomatik durum projesi")
    parent = container.services.task.create_task(project.id, "Üst görev")
    container.services.task.create_task(project.id, "Alt görev", parent_task_id=parent.id)
    tvm = TaskViewModel(container, parent=qapp)
    dialog = TaskDialogViewModel(container, tvm, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    dialog.openEditDialog(parent.id)
    assert dialog.dialogInitialData["has_children"] is True

    dialog.saveTask({"title": "Üst görev (yeni ad)", "status": "AUTO", "priority": "MEDIUM", "task_type": "TASK"})
    QThreadPool.globalInstance().waitForDone(2000)

    saved = container.services.task.get_task(parent.id)
    assert saved.title == "Üst görev (yeni ad)"
    assert saved.status == "TODO"
    assert not dialog.isDialogOpen


def test_task_dialog_viewmodel_when_closed_parent_saved_with_done_should_stay_done(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Kapalı üst görev projesi")
    parent = container.services.task.create_task(project.id, "Üst görev")
    container.services.task.create_task(project.id, "Alt görev", parent_task_id=parent.id)
    tvm = TaskViewModel(container, parent=qapp)
    dialog = TaskDialogViewModel(container, tvm, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    dialog.openEditDialog(parent.id)
    dialog.saveTask({"title": "Üst görev", "status": "DONE", "priority": "MEDIUM", "task_type": "TASK"})
    QThreadPool.globalInstance().waitForDone(2000)

    assert container.services.task.get_task(parent.id).status == "DONE"


def test_task_viewmodel_when_quick_add_should_create_root_then_subtask_and_ignore_blank(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Hızlı ekleme projesi")
    tvm = TaskViewModel(container, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    tvm.quickAddTask("   ")
    tvm.quickAddTask("Sesle eklenen ana görev")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    root = next(t for t in container.services.task.get_tasks(project.id) if t.title == "Sesle eklenen ana görev")
    assert root.parent_task_id is None

    tvm.selectTask(root.id)
    tvm.quickAddTask("Alt görev")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    tasks = container.services.task.get_tasks(project.id)
    child = next(t for t in tasks if t.title == "Alt görev")
    assert child.parent_task_id == root.id
    assert len(tasks) == 2


def test_idea_list_model_and_filters(qapp: QApplication) -> None:
    model = IdeaListModel(parent=qapp)
    i1 = Idea(id=1, title="Yapay Zeka Asistanı", problem="Zaman kaybı", status="RAW", priority="HIGH")
    i2 = Idea(id=2, title="Mobil Barkod Okuyucu", problem="Stok takibi", status="REVIEWING", priority="MEDIUM")
    model.set_ideas([i1, i2])

    assert model.rowCount() == 2
    model.setSearchQuery("Barkod")
    assert model.rowCount() == 1
    model.setSearchQuery("")
    assert model.rowCount() == 2

    model.setStatusFilter("RAW")
    assert model.rowCount() == 1
    model.setStatusFilter("ALL")
    assert model.rowCount() == 2


def test_idea_viewmodel_crud_and_convert(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    ivm = IdeaViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    dialog = IdeaDialogViewModel(container, ivm, parent=qapp)
    assert not dialog.isDialogOpen
    dialog.openCreateDialog()
    assert dialog.isDialogOpen
    assert dialog.dialogMode == "create"
    dialog.closeDialog()
    assert not dialog.isDialogOpen

    idea_title = f"Test Fikir {os.getpid()}"
    dialog.saveIdea({
        "title": idea_title,
        "problem": "Otomasyon eksikliği",
        "solution": "QML arayüzü",
        "target_user": "Geliştiriciler",
        "status": "RAW",
        "priority": "HIGH",
    })
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    ideas = container.idea_controller._service.get_all_ideas()
    created_idea = next((i for i in ideas if i.title == idea_title), None)
    assert created_idea is not None

    ivm.selectIdea(created_idea.id)
    assert ivm.selectedIdeaId == created_idea.id
    assert ivm.selectedIdea.get("title") == idea_title

    ivm.convertToProject(created_idea.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    converted_idea = container.idea_controller._service.get_idea(created_idea.id)
    assert converted_idea is not None
    assert converted_idea.status == "CONVERTED"
    assert converted_idea.converted_project_id is not None

    ivm.deleteIdea(created_idea.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert container.idea_controller.get_idea_sync(created_idea.id) is None


def test_memo_list_model_and_search(qapp: QApplication) -> None:
    model = MemoListModel(parent=qapp)
    m1 = Memo(id=1, title="Toplantı Notları", body="Sprint planlama detayları")
    m2 = Memo(id=2, title="Alışveriş Listesi", body="Ekipman ve kablo")
    model.set_memos([m1, m2])

    assert model.rowCount() == 2
    model.setSearchQuery("Sprint")
    assert model.rowCount() == 1
    model.setSearchQuery("")
    assert model.rowCount() == 2


def test_memo_viewmodel_crud(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    mvm = MemoViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    initial_count = mvm.totalMemos
    memo_title = f"Test Memo {os.getpid()}"
    mvm.createMemo(memo_title)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert mvm.totalMemos >= initial_count + 1
    memo_id = mvm.selectedMemoId
    assert memo_id != 0

    mvm.saveMemo(memo_id, memo_title, "Not gövdesi", '[{"color":"#FFFFFF"}]')
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert mvm.selectedMemo.get("body") == "Not gövdesi"

    # Görsel metodları testi
    from PySide6.QtGui import QImage  # noqa: PLC0415
    assert isinstance(mvm.hasClipboardImage(), bool)
    dummy_img = QImage(32, 32, QImage.Format.Format_RGB32)
    dummy_img.fill(0xFF0000)
    qapp.clipboard().setImage(dummy_img)
    assert mvm.hasClipboardImage() is True
    saved_url = mvm.saveClipboardImage()
    assert saved_url.startswith("file://")
    assert saved_url.endswith(".png")

    mvm.deleteMemo(memo_id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert container.memo_controller.get_sync(memo_id) is None


def test_project_subitems_viewmodel_decisions_notes_resources(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    proj = container.project_controller._service.create_project("Alt Öğeler Test Projesi")
    pvm = ProjectViewModel(container, parent=qapp)
    subitems = ProjectSubitemsViewModel(container, pvm, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    pvm.selectProject(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Karar Ekleme
    subitems.createDecision("Mimari Karar", "QML Kullanımı", "ACCEPTED")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert len(subitems.selectedDecisions) >= 1

    # Not Ekleme
    subitems.createNote("Teknik Not", "Test not içeriği")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert len(subitems.selectedNotes) >= 1

    # Kaynak Ekleme
    subitems.createResource("Qt Docs", "https://doc.qt.io", "DOCUMENT")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert len(subitems.selectedResources) >= 1

    # Karar Silme
    dec_id = subitems.selectedDecisions[0]["id"]
    subitems.deleteDecision(dec_id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Not Silme
    note_id = subitems.selectedNotes[0]["id"]
    subitems.deleteNote(note_id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Kaynak Silme
    res_id = subitems.selectedResources[0]["id"]
    subitems.deleteResource(res_id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()


def test_analytics_viewmodel(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    avm = AnalyticsViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert avm.period == "weekly"
    assert avm.projectId == 0
    assert isinstance(avm.kpis["totalCompleted"], int)
    assert isinstance(avm.kpis["completionRate"], float)
    assert isinstance(avm.kpis["streakDays"], int)
    assert isinstance(avm.kpis["avgCompletionDays"], float)
    assert isinstance(avm.kpis["completedDelta"], int)
    assert isinstance(avm.kpis["hasCompletedDelta"], bool)
    assert isinstance(avm.kpis["avgDaysDelta"], float)
    assert isinstance(avm.kpis["hasAvgDaysDelta"], bool)
    assert isinstance(avm.kpis["openTotal"], int)
    assert isinstance(avm.flowSeries, list)
    assert [s["key"] for s in avm.statusDistribution] == ["TODO", "IN_PROGRESS", "WAITING", "BLOCKED", "DONE", "CANCELLED"]
    assert len(avm.heatmap["cells"]) == 84
    assert isinstance(avm.timeSeries, list)
    assert isinstance(avm.priorityDistribution, list)
    assert all("openValue" in p for p in avm.priorityDistribution)
    assert isinstance(avm.projectDistribution, list)

    avm.setPeriod("monthly")
    assert avm.period == "monthly"

    avm.setProjectId(1)
    assert avm.projectId == 1
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()


def test_archive_viewmodel(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    arch_vm = ArchiveViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    initial_count = arch_vm.count

    # Canlı arşivleme testi: VM zaten ayaktayken yeni bir proje arşivleniyor
    proj = container.project_controller._service.create_project("Arşivlenecek Test Projesi", status="ACTIVE")
    container.project_controller.archive_project(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert arch_vm.count == initial_count + 1
    target = next((p for p in arch_vm.archivedProjects if p["id"] == proj.id), None)
    assert target is not None
    assert target["title"] == "Arşivlenecek Test Projesi"
    assert target["statusLabel"] == "Aktif"

    # Geri yükleme
    arch_vm.restoreProject(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert next((p for p in arch_vm.archivedProjects if p["id"] == proj.id), None) is None

    # Kalıcı silme testi
    container.project_controller.archive_project(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    arch_vm.deleteProject(proj.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()


def test_settings_viewmodel(qapp: QApplication, container: DIContainer) -> None:
    svm = SettingsViewModel(container, parent=qapp)
    assert isinstance(svm.isDark, bool)
    assert len(svm.themePackages) == 6
    assert len(svm.fontFamilies) >= 5
    assert svm.appName != ""
    assert svm.appVersion != ""

    svm.setMode(True)
    assert svm.isDark is True
    svm.setMode(False)
    assert svm.isDark is False

    svm.setThemePackage("indigo")
    assert svm.activePackage == "indigo"

    svm.setFontFamily("Inter")
    assert svm.fontFamily == "Inter"

    svm.setLanguage("en")
    assert svm.currentLanguage == "en"
    svm.setLanguage("tr")
    assert svm.currentLanguage == "tr"

    exp_path = svm.getDefaultExportPath()
    assert exp_path.endswith(".json")


def test_search_viewmodel(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool

    nb = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    svm = SearchViewModel(container, nb, parent=qapp)

    svm.search("al")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    svm.clear()
    assert svm.query == ""
    assert svm.count == 0

    # Navigasyon çağrıları
    svm.selectItem("project", 1)
    assert nb.currentPage == "projects"
    svm.selectItem("task", 1)
    assert nb.currentPage == "tasks"
    svm.selectItem("idea", 1)
    assert nb.currentPage == "ideas"


def test_voice_bridge(qapp: QApplication, container: DIContainer) -> None:
    vb = VoiceBridge(container, parent=qapp)
    assert vb.isListening is False
    assert vb.partialText == ""

    # Sinyal tetikleme testi
    transcripts: list[str] = []
    vb.textTranscribed.connect(transcripts.append)
    vb._on_final("merhaba dünya")
    assert len(transcripts) == 1
    assert transcripts[0] == "merhaba dünya"


def test_voice_bridge_when_toggled_by_owner_should_record_owner_and_stop_on_second_toggle(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    vb = VoiceBridge(container, parent=qapp)
    started: list[str] = []

    def fake_start() -> None:
        started.append(vb.activeOwner)
        vb._is_listening = True

    monkeypatch.setattr(vb, "startListening", fake_start)
    monkeypatch.setattr(vb, "stopListening", lambda: setattr(vb, "_is_listening", False))
    owners: list[str] = []
    vb.activeOwnerChanged.connect(owners.append)

    vb.toggleListeningFor("hizli-ekle")
    assert vb.activeOwner == "hizli-ekle"
    assert started == ["hizli-ekle"]
    assert vb.isListening is True

    # Dinleme sürerken başka düğmeye basmak sahibi değiştirmez, yalnızca durdurur.
    vb.toggleListeningFor("arama")
    assert vb.isListening is False
    assert vb.activeOwner == "hizli-ekle"
    assert owners == ["hizli-ekle"]


def test_voice_bridge_when_state_changes_should_update_processing_and_status(
    qapp: QApplication, container: DIContainer
) -> None:
    vb = VoiceBridge(container, parent=qapp)
    assert vb.isProcessing is False
    assert vb.statusText == ""

    vb._on_state_changed("downloading")
    assert vb.isProcessing is True
    assert "0" in vb.statusText

    vb._on_download_progress(42)
    assert "42" in vb.statusText

    vb._on_started()
    assert vb.isListening is True
    assert vb.isProcessing is False
    assert vb.statusText != ""

    vb._on_partial("merhaba")
    assert vb.partialText == "merhaba"

    vb._on_final("Merhaba.")
    assert vb.partialText == ""

    vb._on_state_changed("transcribing")
    assert vb.isListening is False
    assert vb.isProcessing is True
    assert vb.statusText != ""

    vb._on_finished()
    assert vb.isListening is False
    assert vb.isProcessing is False
    assert vb.partialText == ""
    assert vb.statusText == ""


def test_voice_dictation_when_two_inputs_exist_should_write_only_to_the_owner_input(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QObject  # noqa: PLC0415
    from PySide6.QtQml import QQmlComponent  # noqa: PLC0415

    engine = QQmlApplicationEngine(parent=qapp)
    tb = ThemeBridge(container.theme, container.prefs, parent=qapp)
    ib = I18nBridge(container.strings, parent=qapp)
    vb = VoiceBridge(container, parent=qapp)
    for name, obj in (("themeBridge", tb), ("i18nBridge", ib), ("voiceBridge", vb)):
        engine.rootContext().setContextProperty(name, obj)
    components = Path("presentation/qml/components").resolve().as_uri()
    comp = QQmlComponent(engine)
    comp.setData(
        f"""
        import QtQuick 2.15
        import "{components}"
        Item {{
            width: 400; height: 200
            AppTextInput {{ objectName: "firstInput"; showVoiceInput: true }}
            AppTextInput {{ objectName: "searchInput"; y: 80 }}
        }}
        """.encode(),
        "file:///voice_sheet.qml",
    )
    sheet = comp.create()
    assert sheet is not None, [e.toString() for e in comp.errors()]

    def find_voice_button(item):
        if item.property("ownerId"):
            return item
        for child in item.childItems():
            found = find_voice_button(child)
            if found is not None:
                return found
        return None

    first_input = sheet.findChild(QObject, "firstInput")
    search_input = sheet.findChild(QObject, "searchInput")
    first_button = find_voice_button(first_input)
    assert first_button is not None
    vb._active_owner = first_button.property("ownerId")
    vb._on_started()
    vb._on_partial("örnek canlı metin")
    assert first_input.property("text") == "örnek canlı metin"
    assert search_input.property("text") == ""

    vb._on_final("merhaba dünya")
    assert first_input.property("text") == "merhaba dünya"
    assert search_input.property("text") == ""

    # Önceden metin varken canlı önizleme taslak olarak sona eklenir ve finalde temizlenir.
    first_input.setProperty("text", "Mevcut")
    vb._on_started()
    vb._on_partial("canlı")
    assert first_input.property("text") == "Mevcut canlı"
    vb._on_final("son")
    assert first_input.property("text") == "Mevcut son"
    assert search_input.property("text") == ""
    sheet.deleteLater()
    engine.deleteLater()
    from PySide6.QtCore import QCoreApplication, QEvent  # noqa: PLC0415
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_qml_main_window_loads_successfully(qapp: QApplication, container: DIContainer) -> None:
    setup_modules(container)
    engine = QQmlApplicationEngine(parent=qapp)

    icon_provider = IconImageProvider(container.icons)
    engine.addImageProvider("icons", icon_provider)

    tb = ThemeBridge(container.theme, container.prefs, parent=qapp)
    ib = I18nBridge(container.strings, parent=qapp)
    nb = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    pv = ProjectViewModel(container, parent=qapp)
    psv = ProjectSubitemsViewModel(container, pv, parent=qapp)
    dv = DashboardViewModel(container.dashboard_controller, parent=qapp)
    tv = TaskViewModel(container, parent=qapp)
    tdv = TaskDialogViewModel(container, tv, parent=qapp)
    iv = IdeaViewModel(container, parent=qapp)
    idv = IdeaDialogViewModel(container, iv, parent=qapp)
    mv = MemoViewModel(container, parent=qapp)
    anv = AnalyticsViewModel(container, parent=qapp)
    arv = ArchiveViewModel(container, parent=qapp)
    stv = SettingsViewModel(container, parent=qapp)
    scv = SearchViewModel(container, nb, parent=qapp)
    vb = VoiceBridge(container, parent=qapp)
    uv = UpdateViewModel(container, parent=qapp)

    qapp._test_tb = tb  # type: ignore[attr-defined]
    qapp._test_ib = ib  # type: ignore[attr-defined]
    qapp._test_nb = nb  # type: ignore[attr-defined]
    qapp._test_pv = pv  # type: ignore[attr-defined]
    qapp._test_psv = psv  # type: ignore[attr-defined]
    qapp._test_dv = dv  # type: ignore[attr-defined]
    qapp._test_tv = tv  # type: ignore[attr-defined]
    qapp._test_tdv = tdv  # type: ignore[attr-defined]
    qapp._test_iv = iv  # type: ignore[attr-defined]
    qapp._test_idv = idv  # type: ignore[attr-defined]
    qapp._test_mv = mv  # type: ignore[attr-defined]
    qapp._test_anv = anv  # type: ignore[attr-defined]
    qapp._test_arv = arv  # type: ignore[attr-defined]
    qapp._test_stv = stv  # type: ignore[attr-defined]
    qapp._test_scv = scv  # type: ignore[attr-defined]
    qapp._test_vb = vb  # type: ignore[attr-defined]
    qapp._test_uv = uv  # type: ignore[attr-defined]

    engine.rootContext().setContextProperty("themeBridge", tb)
    engine.rootContext().setContextProperty("i18nBridge", ib)
    engine.rootContext().setContextProperty("navBridge", nb)
    engine.rootContext().setContextProperty("projectViewModel", pv)
    engine.rootContext().setContextProperty("projectSubitemsViewModel", psv)
    engine.rootContext().setContextProperty("dashboardViewModel", dv)
    engine.rootContext().setContextProperty("taskViewModel", tv)
    engine.rootContext().setContextProperty("taskDialogViewModel", tdv)
    engine.rootContext().setContextProperty("ideaViewModel", iv)
    engine.rootContext().setContextProperty("ideaDialogViewModel", idv)
    engine.rootContext().setContextProperty("memoViewModel", mv)
    engine.rootContext().setContextProperty("analyticsViewModel", anv)
    engine.rootContext().setContextProperty("archiveViewModel", arv)
    engine.rootContext().setContextProperty("settingsViewModel", stv)
    engine.rootContext().setContextProperty("searchViewModel", scv)
    engine.rootContext().setContextProperty("voiceBridge", vb)
    engine.rootContext().setContextProperty("updateViewModel", uv)

    qml_file = Path("presentation/qml/main.qml")
    engine.load(str(qml_file))

    assert len(engine.rootObjects()) > 0

    # Tüm sayfalar arası geçiş testi
    for page_key in ["dashboard", "projects", "ideas", "tasks", "memo", "analytics", "archive", "guide", "info", "settings"]:
        nb.navigateTo(page_key)
        qapp.processEvents()

    from PySide6.QtCore import QCoreApplication, QEvent, QThreadPool  # noqa: PLC0415
    from PySide6.QtQml import QQmlComponent  # noqa: PLC0415

    created_objs: list[object] = []
    try:
        for view_file in [
            "presentation/qml/views/DashboardView.qml",
            "presentation/qml/views/ProjectsView.qml",
            "presentation/qml/views/IdeasView.qml",
            "presentation/qml/views/TasksView.qml",
            "presentation/qml/views/MemoView.qml",
            "presentation/qml/views/AnalyticsView.qml",
            "presentation/qml/views/ArchiveView.qml",
            "presentation/qml/views/GuideView.qml",
            "presentation/qml/views/InfoView.qml",
            "presentation/qml/views/SettingsView.qml",
            "presentation/qml/dialogs/ProjectDialog.qml",
            "presentation/qml/dialogs/TaskDialog.qml",
            "presentation/qml/dialogs/IdeaDialog.qml",
            "presentation/qml/dialogs/UpdateDialog.qml",
            "presentation/qml/components/GlobalSearchModal.qml",
        ]:
            comp = QQmlComponent(engine, view_file)
            errs = [e.toString() for e in comp.errors()]
            assert comp.isReady(), f"Bileşen yüklenemedi {view_file}: {errs}"
            obj = comp.create()
            assert obj is not None
            created_objs.append(obj)
            qapp.processEvents()
    finally:
        for obj in created_objs:
            if hasattr(obj, "deleteLater"):
                try:
                    obj.deleteLater()
                except RuntimeError:
                    pass
        for root_obj in engine.rootObjects():
            if hasattr(root_obj, "close"):
                try:
                    root_obj.close()
                except RuntimeError:
                    pass
        vb.shutdown()
        QThreadPool.globalInstance().waitForDone(3000)
        engine.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_window_geometry_persistence_and_centering(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtQuick import QQuickWindow  # noqa: PLC0415

    from presentation.window_geometry import setup_window_geometry  # noqa: PLC0415

    prefs = container.prefs

    # 1. Konum kaydetme ve okuma doğrulaması
    prefs.save_window_rect(100, 80, 600, 500, False)
    assert prefs.load_window_rect() == (100, 80, 600, 500, False)

    # 2. Geçerli kayıtlı konumun pencereye uygulanması
    win = QQuickWindow()
    setup_window_geometry(win, prefs, qapp)
    assert win.x() == 100
    assert win.y() == 80
    assert win.width() == 600
    assert win.height() == 500

    # 3. Ekran dışı (offscreen) geçersiz koordinatların güvenli şekilde aktif ekranda kurtarılması
    prefs.save_window_rect(-9999, -9999, 1200, 800, False)
    win_recovered = QQuickWindow()
    setup_window_geometry(win_recovered, prefs, qapp)
    assert win_recovered.x() != -9999
    assert win_recovered.y() != -9999
    assert any(s.availableGeometry().contains(win_recovered.geometry()) for s in qapp.screens())

    prefs.save_window_rect(0, 0, 0, 0, False)
    prefs._settings.remove("window/rect")


def test_fit_rect_to_screen_when_saved_at_screen_top_should_leave_room_for_title_bar() -> None:
    from PySide6.QtCore import QRect  # noqa: PLC0415

    from presentation.window_geometry import fit_rect_to_screen  # noqa: PLC0415

    avail = QRect(0, 0, 1920, 1040)

    fitted = fit_rect_to_screen(QRect(0, 0, 1920, 1040), avail, top_margin=31)

    assert fitted.top() >= 31
    assert fitted.bottom() <= avail.bottom()
    assert fitted.width() <= avail.width()


def test_fit_rect_to_screen_when_saved_below_screen_should_pull_back_inside() -> None:
    from PySide6.QtCore import QRect  # noqa: PLC0415

    from presentation.window_geometry import fit_rect_to_screen  # noqa: PLC0415

    avail = QRect(0, 0, 1366, 728)

    fitted = fit_rect_to_screen(QRect(1300, 700, 800, 600), avail, top_margin=31)

    assert avail.contains(fitted)
    assert fitted.top() >= 31


def test_project_viewmodel_tasks_and_stage_progress(qapp: QApplication, container: DIContainer) -> None:
    from PySide6.QtCore import QThreadPool
    pvm = ProjectViewModel(container, parent=qapp)
    proj = container.project_controller._service.create_project("Görev ve Aşama Testi")
    QThreadPool.globalInstance().waitForDone(2000)
    pvm.selectProject(proj.id)
    assert pvm.selectedProjectId == proj.id
    assert len(pvm.selectedTasks) == 0

    pvm.addTask("İlk Görev")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert len(pvm.selectedTasks) == 1
    t = pvm.selectedTasks[0]
    assert t["title"] == "İlk Görev"
    assert not t["is_done"]

    pvm.toggleTaskStatus(t["id"])
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert pvm.selectedTasks[0]["is_done"]
    assert pvm.selectedProject["progress"] == 0

    active_stage = next(s for s in pvm.selectedStages if s["status"] == "ACTIVE")
    pvm.completeStage(active_stage["id"])
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert pvm.selectedProject["progress"] == 12
    row_idx = next(
        i for i in range(pvm.model.rowCount())
        if pvm.model.data(pvm.model.index(i, 0), ProjectListModel.IdRole) == proj.id
    )
    assert pvm.model.data(pvm.model.index(row_idx, 0), ProjectListModel.ProgressRole) == 12

    pvm.deleteTask(t["id"])
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert len(pvm.selectedTasks) == 0


def test_qml_drawing_canvas_operations(qapp: QApplication, container: DIContainer) -> None:
    import json

    from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent

    from presentation.viewmodels.i18n_bridge import I18nBridge
    from presentation.viewmodels.theme_bridge import ThemeBridge

    engine = QQmlApplicationEngine(parent=qapp)
    tb = ThemeBridge(container.theme, container.prefs, parent=qapp)
    ib = I18nBridge(container.strings, parent=qapp)
    engine.rootContext().setContextProperty("themeBridge", tb)
    engine.rootContext().setContextProperty("i18nBridge", ib)

    comp = QQmlComponent(engine, "presentation/qml/views/memo/DrawingCanvas.qml")
    assert comp.isReady(), f"DrawingCanvas yüklenemedi: {[e.toString() for e in comp.errors()]}"
    canvas = comp.create()
    assert canvas is not None

    # 1. Eski format yükleme geriye dönük uyumluluk testi
    legacy_json = json.dumps([{"points": [{"x": 10, "y": 10}, {"x": 20, "y": 20}], "color": "#EF4444", "width": 3}])
    canvas.loadDrawingJson(legacy_json)
    items = json.loads(canvas.getDrawingJson())
    assert len(items) == 1
    assert items[0]["type"] == "pen"
    assert items[0]["color"] == "#EF4444"

    # 2. Yeni şekiller yükleme ve getDrawingJson testi
    shapes = [
        {"type": "line", "x1": 0, "y1": 0, "x2": 50, "y2": 50, "color": "#3B82F6", "width": 2},
        {"type": "arrow", "x1": 10, "y1": 20, "x2": 80, "y2": 90, "color": "#10B981", "width": 4},
        {"type": "rect", "x": 10, "y": 20, "w": 100, "h": 50, "color": "#F59E0B", "width": 2, "fill": ""},
        {"type": "round_rect", "x": 15, "y": 25, "w": 90, "h": 40, "r": 8, "color": "#8B5CF6", "width": 2, "fill": ""},
        {"type": "circle", "cx": 100, "cy": 100, "rx": 30, "ry": 20, "color": "#EF4444", "width": 3, "fill": ""}
    ]
    canvas.loadDrawingJson(json.dumps(shapes))
    loaded = json.loads(canvas.getDrawingJson())
    assert len(loaded) == 5
    assert loaded[1]["type"] == "arrow"
    assert loaded[2]["type"] == "rect"

    # 3. Temizle ve Geri Al (Undo/Redo) testi
    canvas.clearCanvas()
    assert len(json.loads(canvas.getDrawingJson())) == 0
    assert canvas.property("canUndo") is True

    # 4. Renk seçimi silgiden çıkarır
    canvas.setProperty("activeTool", "eraser")
    canvas.selectColor("#3B82F6")
    assert canvas.property("activeTool") == "pen"
    assert canvas.property("currentColor") == "#3B82F6"

    canvas.undo()
    assert len(json.loads(canvas.getDrawingJson())) == 5
    assert canvas.property("canRedo") is True

    # 5. Şekil metni güncelleme testi
    canvas.openTextEditor(2)
    canvas.applyBlockText("Kutu Etiketi")
    updated = json.loads(canvas.getDrawingJson())
    assert updated[2]["text"] == "Kutu Etiketi"

    canvas.loadDrawingJson(json.dumps(shapes))
    canvas.clearCanvas()
    canvas.undo()
    canvas.redo()
    assert len(json.loads(canvas.getDrawingJson())) == 0

    # 6. Arka plan görseli testi
    test_img_url = "file:///C:/path/to/test.png"
    canvas.setBackgroundImage(test_img_url)
    assert canvas.property("backgroundImage") == test_img_url
    data_with_img = json.loads(canvas.getDrawingJson())
    assert isinstance(data_with_img, dict)
    assert data_with_img.get("backgroundImage") == test_img_url

    # Geri alma ile görselin temizlenmesi
    canvas.undo()
    assert canvas.property("backgroundImage") == ""

    # Yükleme ile görselin geri gelmesi
    canvas.loadDrawingJson(json.dumps(data_with_img))
    assert canvas.property("backgroundImage") == test_img_url

    # 7. Araç çubuğu düğmeleri durumu tuvalde değiştirmeli (çubuk durum tutmaz, sinyalle bildirir)
    from PySide6.QtCore import QMetaObject  # noqa: PLC0415

    def find_button(item, label):
        if item.property("text") == label:
            return item
        for child in item.childItems():
            found = find_button(child, label)
            if found is not None:
                return found
        return None

    rect_button = find_button(canvas, ib.tr("tool_rect", "Kutu"))
    assert rect_button is not None
    QMetaObject.invokeMethod(rect_button, "click")
    assert canvas.property("activeTool") == "rect"
    pen_button = find_button(canvas, ib.tr("tool_pen", "Kalem"))
    QMetaObject.invokeMethod(pen_button, "click")
    assert canvas.property("activeTool") == "pen"

    # Asenkron Image bir görsel okuyucu iş parçacığı başlatır; motor süreç çıkışına kadar yaşarsa
    # kapanış sonsuza dek takılır. Bu yüzden nesneleri açıkça, olay döngüsü olmadan silerek bitir.
    from PySide6.QtCore import QCoreApplication, QEvent  # noqa: PLC0415
    canvas.clearBackgroundImage()
    canvas.deleteLater()
    engine.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_idea_conversion_when_triggered_should_refresh_projects_tasks_and_dashboard(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    pvm = ProjectViewModel(container, parent=qapp)
    tvm = TaskViewModel(container, parent=qapp)
    dvm = DashboardViewModel(container.dashboard_controller, parent=qapp)
    ivm = IdeaViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    initial_projects = pvm.model.rowCount()

    idea = container.services.idea.create_idea("Dönüşecek Fikir", problem="Sorun")
    ivm.convertToProject(idea.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert pvm.model.rowCount() == initial_projects + 1
    assert any(p["title"] == "Dönüşecek Fikir" for p in tvm.projects)
    assert any(i["title"] == "Dönüşecek Fikir" and i["status"] == "CONVERTED" for i in dvm.recentIdeas)


def test_task_viewmodel_and_toolbar_when_project_selected_should_persist_and_keep_selection(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QCoreApplication, QEvent, QThreadPool  # noqa: PLC0415
    from PySide6.QtQml import QQmlComponent  # noqa: PLC0415

    p1 = container.services.project.create_project("Birinci Proje")
    p2 = container.services.project.create_project("İkinci Proje")
    container.prefs.save_last_task_project_id(0)

    tvm1 = TaskViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert tvm1.selectedProjectId == p1.id

    tvm1.selectProject(p2.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert container.prefs.load_last_task_project_id() == p2.id

    # Yeni TaskViewModel açılışta en son seçili p2 projesini yüklemeli
    tvm2 = TaskViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert tvm2.selectedProjectId == p2.id

    # TaskToolbar QML bileşeni yüklendiğinde seçili projeyi ilk projeye sıfırlamamalı
    engine = QQmlApplicationEngine(parent=qapp)
    engine.addImageProvider("icons", IconImageProvider(container.icons))
    tb = ThemeBridge(container.theme, container.prefs, parent=qapp)
    ib = I18nBridge(container.strings, parent=qapp)
    engine.rootContext().setContextProperty("themeBridge", tb)
    engine.rootContext().setContextProperty("i18nBridge", ib)
    engine.rootContext().setContextProperty("taskViewModel", tvm2)
    engine.rootContext().setContextProperty("taskDialogViewModel", TaskDialogViewModel(container, tvm2, parent=qapp))

    comp = QQmlComponent(engine, "presentation/qml/views/tasks/TaskToolbar.qml")
    assert comp.isReady(), [e.toString() for e in comp.errors()]
    toolbar = comp.create()
    assert toolbar is not None
    qapp.processEvents()

    assert tvm2.selectedProjectId == p2.id

    toolbar.deleteLater()
    engine.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_memo_viewmodel_auto_save_should_persist_silently_without_toast_or_reset(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    mvm = MemoViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    mvm.createMemo("Oto Kayıt Notu")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    memo_id = mvm.selectedMemoId

    toasts: list[dict[str, object]] = []
    selected_signals: list[int] = []
    container.event_bus.subscribe("toast.show", lambda **kw: toasts.append(kw))
    mvm.selectedMemoChanged.connect(lambda: selected_signals.append(1))

    mvm.autoSaveMemo(memo_id, "Oto Kayıt Notu Güncel", "Otomatik içerik", "")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert toasts == []
    assert selected_signals == []
    assert mvm.selectedMemo.get("title") == "Oto Kayıt Notu Güncel"
    assert mvm.selectedMemo.get("body") == "Otomatik içerik"
    saved = container.memo_controller.get_sync(memo_id)
    assert saved is not None and saved.title == "Oto Kayıt Notu Güncel" and saved.body == "Otomatik içerik"

    # Değişiklik yoksa autoSaveMemo DB'ye gereksiz yazmamalı; silinmiş notta sessizce dönmeli
    mvm.autoSaveMemo(memo_id, "Oto Kayıt Notu Güncel", "Otomatik içerik", "")
    mvm.deleteMemo(memo_id)
    mvm.autoSaveMemo(memo_id, "Silinmiş", "İçerik", "")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()


def test_task_list_model_checklist_items_and_expand_toggle(qapp: QApplication) -> None:
    from domain.models.checklist_item import ChecklistItem  # noqa: PLC0415

    model = TaskListModel(parent=qapp)
    task = Task(id=1, project_id=1, parent_task_id=None, order_index=0, title="Kontrollü", status="TODO", priority="MEDIUM", task_type="TASK")
    task.checklist_items = [
        ChecklistItem(id=10, task_id=1, text="Birinci", is_done=False, order_index=0),
        ChecklistItem(id=11, task_id=1, text="İkinci", is_done=True, order_index=1),
    ]
    model.set_tasks([task])

    idx = model.index(0, 0)
    assert model.data(idx, TaskListModel.IsChecklistExpandedRole) is False
    items = model.data(idx, TaskListModel.ChecklistItemsRole)
    assert items == [
        {"id": 10, "text": "Birinci", "isDone": False},
        {"id": 11, "text": "İkinci", "isDone": True},
    ]

    model.toggleChecklistExpanded(1)
    assert model.data(idx, TaskListModel.IsChecklistExpandedRole) is True
    model.toggleChecklistExpanded(1)
    assert model.data(idx, TaskListModel.IsChecklistExpandedRole) is False


def test_task_viewmodel_move_task_relative_and_dialog_checklist_sync(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    project = container.services.project.create_project("Sürükle Bırak Projesi")
    first = container.services.task.create_task(project.id, "İlk")
    second = container.services.task.create_task(project.id, "İkinci")
    third = container.services.task.create_task(project.id, "Üçüncü")

    tvm = TaskViewModel(container, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # İlk görsel sıra: Üçüncü, İkinci, İlk -> İlk'i Üçüncü'nün önüne al
    tvm.moveTaskRelative(first.id, third.id, "before")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert [t.id for t in tvm.cached_tasks()] == [first.id, third.id, second.id]

    # Üçüncü'yü İkinci'nin arkasına al -> İlk, İkinci, Üçüncü
    tvm.moveTaskRelative(third.id, second.id, "after")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert [t.id for t in tvm.cached_tasks()] == [first.id, second.id, third.id]

    # Üçüncü'yü İlk'in alt görevi yap
    tvm.moveTaskRelative(third.id, first.id, "into")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    reloaded_third = container.services.task.get_task(third.id)
    assert reloaded_third.parent_task_id == first.id

    # Döngüsel taşıma engellenmeli (İlk'i kendi alt görevi Üçüncü'nün içine bırakma)
    tvm.moveTaskRelative(first.id, third.id, "into")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert container.services.task.get_task(first.id).parent_task_id is None

    # TaskDialog düzenleme ekranında checklist ekleme/silme/durum güncelleme senkronizasyonu
    item_a = container.services.task.add_checklist_item(second.id, "Adım A")
    container.services.task.add_checklist_item(second.id, "Adım B")
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    dialog = TaskDialogViewModel(container, tvm, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    dialog.openEditDialog(second.id)
    dialog.saveTask({
        "title": "İkinci",
        "status": "TODO",
        "priority": "MEDIUM",
        "task_type": "TASK",
        "checklist_items": [
            {"id": item_a.id, "text": "Adım A", "isDone": True},
            {"id": 0, "text": "Adım C", "isDone": False},
        ],
    })
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    updated_second = container.services.task.get_task(second.id)
    assert [(c.text, c.is_done) for c in updated_second.checklist_items] == [
        ("Adım A", True),
        ("Adım C", False),
    ]


def test_project_list_model_when_filtered_by_blocked_and_sorted_should_order_correctly(
    qapp: QApplication,
) -> None:
    model = ProjectListModel(parent=qapp)
    p1 = Project(id=1, title="Zeta", status="ACTIVE", priority="LOW", progress_percent=20)
    p2 = Project(id=2, title="Alpha", status="BLOCKED", priority="CRITICAL", progress_percent=60)
    p3 = Project(id=3, title="İnci", status="ACTIVE", priority="HIGH", progress_percent=90)
    model.set_projects([p1, p2, p3])

    assert model.totalCount == 3
    assert model.statusCounts["ALL"] == 3
    assert model.statusCounts["ACTIVE"] == 2
    assert model.statusCounts["BLOCKED"] == 1
    assert model.statusCounts["PLANNED"] == 0

    model.setStatusFilter("BLOCKED")
    assert model.count == 1
    assert model.data(model.index(0, 0), ProjectListModel.TitleRole) == "Alpha"

    model.setStatusFilter("ALL")
    model.setSortBy("priority")
    assert [model.data(model.index(i, 0), ProjectListModel.TitleRole) for i in range(3)] == [
        "Alpha",
        "İnci",
        "Zeta",
    ]

    model.setSortBy("progress_desc")
    assert [model.data(model.index(i, 0), ProjectListModel.TitleRole) for i in range(3)] == [
        "İnci",
        "Alpha",
        "Zeta",
    ]

    model.setSortBy("title_asc")
    assert [model.data(model.index(i, 0), ProjectListModel.TitleRole) for i in range(3)] == [
        "Alpha",
        "İnci",
        "Zeta",
    ]


def test_project_viewmodel_when_tasks_have_hierarchy_should_flatten_in_tree_order(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    project = container.services.project.create_project(title="Hiyerarşi Projesi")
    parent = container.services.task.create_task(project.id, "Ana Grup", status="IN_PROGRESS")
    child_a = container.services.task.create_task(
        project.id, "Alt A", parent_task_id=parent.id, status="DONE"
    )
    child_b = container.services.task.create_task(
        project.id, "Alt B", parent_task_id=parent.id, status="BLOCKED"
    )
    other = container.services.task.create_task(project.id, "Diğer Görev", status="TODO")
    assert child_a.id and child_b.id and other.id

    pvm = ProjectViewModel(container, parent=qapp)
    pvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Aynı parent altındaki kardeşler order_index sırasına göre düzleştirilir ve üstünün hemen altında yer alır.
    titles = [t["title"] for t in pvm.selectedTasks]
    parent_idx = titles.index("Ana Grup")
    child_a_idx = titles.index("Alt A")
    child_b_idx = titles.index("Alt B")
    assert abs(child_a_idx - parent_idx) <= 2
    assert abs(child_b_idx - parent_idx) <= 2
    assert pvm.selectedTasks[parent_idx]["level"] == 0
    assert pvm.selectedTasks[parent_idx]["has_children"] is True
    assert pvm.selectedTasks[child_a_idx]["level"] == 1
    assert pvm.selectedTasks[child_b_idx]["level"] == 1
    assert pvm.selectedTasks[child_a_idx]["wbs_code"].startswith(
        pvm.selectedTasks[parent_idx]["wbs_code"] + "."
    )

    summary = pvm.selectedTaskSummary
    assert summary["total"] == 4
    assert summary["done"] == 1
    assert summary["in_progress"] == 1
    assert summary["blocked"] == 1
    assert summary["todo"] == 1


def test_project_viewmodel_when_selected_project_archived_should_advance_selection_and_restore(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool

    p1 = container.services.project.create_project(title="Arşiv Test 1", status="ACTIVE")
    p2 = container.services.project.create_project(title="Arşiv Test 2", status="PLANNED")

    pvm = ProjectViewModel(container, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    pvm.selectProject(p1.id)
    assert pvm.selectedProjectId == p1.id

    pvm.archiveProject(p1.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert pvm.selectedProjectId == p2.id
    assert pvm.selectedProject.get("title") == "Arşiv Test 2"

    pvm.restoreProject(p1.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    ids = [p.id for p in container.services.project.get_all_projects(include_archived=False)]
    assert p1.id in ids


def test_navigation_bridge_toast_action_when_triggered_should_invoke_and_clear(
    qapp: QApplication, container: DIContainer
) -> None:
    bridge = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    called: list[str] = []

    container.event_bus.publish(
        "toast.show",
        message="Silindi",
        type_="info",
        duration=5000,
        action_label="Geri Al",
        on_action=lambda: called.append("undo"),
    )

    assert bridge.toastActionLabel == "Geri Al"
    bridge.triggerToastAction()
    assert called == ["undo"]
    assert bridge.toastActionLabel == ""

    container.event_bus.publish(
        "toast.show",
        message="Bilgi",
        type_="info",
        action_label="Geri Al",
        on_action=lambda: called.append("never"),
    )
    bridge.clearToastAction()
    assert bridge.toastActionLabel == ""
    bridge.triggerToastAction()
    assert called == ["undo"]


def test_task_viewmodel_undo_when_status_toggled_or_subtree_deleted_should_restore(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    project = container.services.project.create_project("Geri Al Projesi")
    parent = container.services.task.create_task(project.id, "Ana Görev", status="TODO")
    child = container.services.task.create_task(
        project.id, "Alt Görev", parent_task_id=parent.id, status="TODO"
    )
    container.services.task.add_checklist_item(child.id, "Madde 1")
    item_done = container.services.task.add_checklist_item(child.id, "Madde 2")
    container.services.task.toggle_checklist_item(item_done.id)

    nb = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    tvm = TaskViewModel(container, parent=qapp)
    tvm.selectProject(project.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    # Durum değiştirme → Geri Al
    tvm.toggleTaskStatus(parent.id)
    assert container.services.task.get_task(parent.id).status == "DONE"
    assert nb.toastActionLabel != ""
    nb.triggerToastAction()
    assert container.services.task.get_task(parent.id).status == "IN_PROGRESS"

    # Görev + alt görev + checklist silme → Geri Al
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    tvm.deleteTask(parent.id)
    assert container.services.task.get_tasks(project.id) == []
    assert nb.toastActionLabel != ""
    nb.triggerToastAction()
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    restored = container.services.task.get_tasks(project.id)
    assert len(restored) == 2
    r_parent = next(t for t in restored if t.parent_task_id is None)
    r_child = next(t for t in restored if t.parent_task_id == r_parent.id)
    assert r_parent.title == "Ana Görev"
    assert r_child.title == "Alt Görev"
    assert [(c.text, c.is_done) for c in r_child.checklist_items] == [("Madde 1", False), ("Madde 2", True)]


def test_dashboard_viewmodel_in_progress_tasks_when_completed_should_refresh(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    project = container.services.project.create_project("Aktif Pano Projesi")
    task = container.services.task.create_task(project.id, "Devam eden iş", status="IN_PROGRESS")
    dvm = DashboardViewModel(container.dashboard_controller, parent=qapp)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert [t["id"] for t in dvm.inProgressTasks] == [task.id]

    container.task_controller.toggle_status(task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()
    assert dvm.inProgressTasks == []


def test_search_viewmodel_quick_capture_and_task_focus(
    qapp: QApplication, container: DIContainer
) -> None:
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    project = container.services.project.create_project("Hızlı Yakalama Projesi")
    nb = NavigationBridge(container.prefs, container.event_bus, parent=qapp)
    tvm = TaskViewModel(container, parent=qapp)
    svm = SearchViewModel(container, nb, parent=qapp)

    assert svm.quickCreateTask(project.id, "Paletten görev") is True
    assert svm.quickCreateTask(0, "Projesi yok") is False
    assert svm.quickCreateTask(project.id, "   ") is False
    assert svm.quickCreateIdea("Paletten fikir") is True
    assert svm.quickCreateIdea("  ") is False

    created_task = next(
        t for t in container.services.task.get_tasks(project.id) if t.title == "Paletten görev"
    )
    assert any(i.title == "Paletten fikir" for i in container.services.idea.get_all_ideas())

    svm._on_search_completed({
        "projects": [],
        "tasks": [{"id": created_task.id, "project_id": project.id, "title": created_task.title, "description": ""}],
        "ideas": [],
    })
    svm.selectItem("task", created_task.id)
    QThreadPool.globalInstance().waitForDone(2000)
    qapp.processEvents()

    assert nb.currentPage == "tasks"
    assert tvm.selectedProjectId == project.id
    assert tvm.selectedTaskId == created_task.id


def test_guide_screenshots_when_checked_should_all_exist_and_be_non_empty() -> None:
    guide_dir = Path(__file__).resolve().parents[1] / "resources" / "images" / "guide"
    expected = (
        "dashboard.png",
        "projects.png",
        "tasks.png",
        "ideas.png",
        "memo.png",
        "analytics.png",
        "search_palette.png",
        "settings.png",
    )
    for name in expected:
        path = guide_dir / name
        assert path.is_file(), f"Eksik kılavuz ekran görüntüsü: {path}"
        assert path.stat().st_size > 10_000, f"Kılavuz ekran görüntüsü beklenmedik şekilde küçük: {path}"






