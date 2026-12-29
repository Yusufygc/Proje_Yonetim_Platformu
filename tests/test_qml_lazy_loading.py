"""QML tembel yükleme ve sayfa önbelleği testleri; gerçek uygulama kablolamasını kullanır."""
from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from PySide6.QtCore import (
    QCoreApplication,
    QEvent,
    QObject,
    QThreadPool,
    QtMsgType,
    qInstallMessageHandler,
)
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

import main_qml
from app.di_container import DIContainer
from infrastructure.database.db_manager import DatabaseManager

PAGES = ["dashboard", "projects", "ideas", "tasks", "memo", "analytics", "archive", "guide", "info", "settings"]
# Uygulamayla aynı stil; QML yüklenmeden önce (test toplama anında) kurulmalı.
QQuickStyle.setStyle("Basic")

_DRAWING = json.dumps([{"type": "line", "x1": 0, "y1": 0, "x2": 9, "y2": 9, "color": "#3B82F6", "width": 2}])


@dataclass
class QmlApp:
    container: DIContainer
    window: QQuickWindow
    bridges: dict[str, QObject]
    warnings: list[str]

    def go(self, page: str) -> None:
        self.bridges["navBridge"].navigateTo(page)  # type: ignore[attr-defined]
        settle()

    def find(self, name: str) -> QQuickItem | None:
        return find_item(self.window.contentItem(), name)

    def loader(self, page: str) -> QQuickItem:
        found = self.find(f"pageLoader_{page}")
        assert found is not None, page
        return found


def settle() -> None:
    for _ in range(4):
        QThreadPool.globalInstance().waitForDone(3000)
        QCoreApplication.processEvents()


def find_item(item: QQuickItem, name: str) -> QQuickItem | None:
    if item.objectName() == name:
        return item
    for child in item.childItems():
        found = find_item(child, name)
        if found is not None:
            return found
    return None


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


@pytest.fixture
def qml_app(qapp: QApplication, tmp_path: Path) -> Iterator[QmlApp]:
    DatabaseManager._instance = None
    DIContainer._instance = None
    DatabaseManager.instance(f"sqlite:///{tmp_path / 'qml.db'}").create_all_tables()
    container = DIContainer.instance()
    container.bootstrap()
    warnings: list[str] = []

    def _collect(kind: QtMsgType, _context: object, message: str) -> None:
        if kind != QtMsgType.QtDebugMsg and ".qml" in message:
            warnings.append(message)

    previous = qInstallMessageHandler(_collect)
    bridges = main_qml._create_bridges(container, qapp)
    engine = main_qml._load_engine(container, qapp, bridges)
    assert engine is not None
    settle()
    window = engine.rootObjects()[0]
    assert isinstance(window, QQuickWindow)
    try:
        yield QmlApp(container, window, bridges, warnings)
    finally:
        window.close()
        voice = bridges.get("voiceBridge")
        if voice is not None and hasattr(voice, "shutdown"):
            voice.shutdown()
        QThreadPool.globalInstance().waitForDone(3000)
        engine.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QCoreApplication.processEvents()
        for bridge in bridges.values():
            bridge.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QCoreApplication.processEvents()
        qInstallMessageHandler(previous)


def test_main_window_when_started_should_instantiate_only_dashboard(qml_app: QmlApp) -> None:
    active = [page for page in PAGES if qml_app.loader(page).property("active")]

    assert active == ["dashboard"]


def test_navigation_should_keep_visited_pages_alive_and_toggle_visibility(qml_app: QmlApp) -> None:
    for page in PAGES:
        qml_app.go(page)
        assert qml_app.loader(page).property("item") is not None, page
    first = qml_app.loader("tasks").property("item")
    qml_app.go("tasks")
    qml_app.go("dashboard")
    qml_app.go("tasks")

    assert qml_app.loader("tasks").property("item") is first
    assert [page for page in PAGES if qml_app.loader(page).property("visible")] == ["tasks"]
    assert qml_app.warnings == []


def test_language_change_should_rebuild_only_the_current_page(qml_app: QmlApp) -> None:
    qml_app.go("projects")
    qml_app.go("settings")
    strings = qml_app.container.strings
    original = strings.current_language

    strings.set_language("en" if original == "tr" else "tr")
    settle()
    active = [page for page in PAGES if qml_app.loader(page).property("active")]
    strings.set_language(original)
    settle()

    assert active == ["settings"]


def test_projects_page_when_opened_should_not_instantiate_hidden_views(qml_app: QmlApp) -> None:
    qml_app.container.services.project.create_project("Tembel")
    qml_app.go("projects")
    hidden = ["gridViewLoader", "tableViewLoader", "projectDialogLoader", "deleteConfirmLoader"]

    assert [name for name in hidden if qml_app.find(name).property("item") is not None] == []  # type: ignore[union-attr]


def test_memo_editor_when_drawing_tab_closed_should_keep_drawing_on_save(qml_app: QmlApp) -> None:
    memo = qml_app.container.services.memo.create("Çizimli")
    qml_app.container.services.memo.update(memo.id, drawing_data=_DRAWING)
    qml_app.go("memo")
    view_model = qml_app.bridges["memoViewModel"]
    view_model.loadMemos()  # type: ignore[attr-defined]
    settle()
    view_model.selectMemo(memo.id)  # type: ignore[attr-defined]
    settle()
    loader = qml_app.find("drawingCanvasLoader")
    assert loader is not None
    assert loader.property("item") is None

    qml_app.find("memoTitleInput").setProperty("text", "Yeni başlık")  # type: ignore[union-attr]
    qml_app.go("dashboard")

    saved = qml_app.container.services.memo.get_by_id(memo.id)
    assert (saved.title, saved.drawing_data) == ("Yeni başlık", _DRAWING)


def test_memo_editor_when_drawing_tab_opened_should_load_stored_drawing(qml_app: QmlApp) -> None:
    memo = qml_app.container.services.memo.create("Açılan")
    qml_app.container.services.memo.update(memo.id, drawing_data=_DRAWING)
    qml_app.go("memo")
    view_model = qml_app.bridges["memoViewModel"]
    view_model.loadMemos()  # type: ignore[attr-defined]
    settle()
    view_model.selectMemo(memo.id)  # type: ignore[attr-defined]
    settle()
    editor = qml_app.find("memoEditor")
    assert editor is not None

    editor.setProperty("currentTab", 2)
    settle()
    canvas = qml_app.find("drawingCanvasLoader").property("item")  # type: ignore[union-attr]

    assert canvas is not None
    assert json.loads(canvas.getDrawingJson()) == json.loads(_DRAWING)


def test_project_dialog_when_created_already_open_should_fill_the_form(qml_app: QmlApp) -> None:
    project = qml_app.container.services.project.create_project("Düzenlenecek")
    view_model = qml_app.bridges["projectViewModel"]
    qml_app.go("projects")
    view_model.loadProjects()  # type: ignore[attr-defined]
    settle()
    view_model.selectProject(project.id)  # type: ignore[attr-defined]
    settle()

    view_model.openEditDialog(project.id)  # type: ignore[attr-defined]
    settle()
    title = qml_app.find("projectTitleInput")
    assert title is not None
    filled = title.property("text")
    view_model.closeDialog()  # type: ignore[attr-defined]
    settle()

    assert filled == "Düzenlenecek"
    assert qml_app.find("projectDialogLoader").property("item") is None  # type: ignore[union-attr]
    assert qml_app.warnings == []


def test_project_delete_and_subitem_dialogs_should_open_on_first_request(qml_app: QmlApp) -> None:
    project = qml_app.container.services.project.create_project("Diyaloglar")
    qml_app.go("projects")
    qml_app.bridges["projectViewModel"].loadProjects()  # type: ignore[attr-defined]
    settle()
    qml_app.bridges["projectViewModel"].selectProject(project.id)  # type: ignore[attr-defined]
    settle()
    view = qml_app.loader("projects").property("item")
    panel = qml_app.find("projectDetailPanel")
    assert panel is not None

    opened: list[str] = []
    for tab, dialog in ((2, "addDecisionDialog"), (3, "addNoteDialog"), (4, "addResourceDialog"), (5, "addOutputDialog")):
        assert qml_app.find(dialog) is None
        panel.setProperty("currentTab", tab)
        settle()
        qml_app.find(f"projectTabLoader_{tab}").property("item").addRequested.emit()  # type: ignore[union-attr]
        found = qml_app.find(dialog)
        assert found is not None and found.property("visible")
        opened.append(dialog)
        found.close()  # type: ignore[attr-defined]
    view.requestDeleteProject(project.id, project.title)
    confirm = qml_app.find("deleteConfirmLoader")
    assert confirm is not None

    assert len(opened) == 4
    assert confirm.property("item").property("isOpen") is True
    assert qml_app.warnings == []


def test_project_grid_when_many_projects_should_create_only_visible_cards(qml_app: QmlApp) -> None:
    for index in range(60):
        qml_app.container.services.project.create_project(f"Kart {index:02d}")
    qml_app.go("projects")
    qml_app.bridges["projectViewModel"].loadProjects()  # type: ignore[attr-defined]
    settle()

    qml_app.loader("projects").property("item").setProperty("viewMode", "grid")
    settle()
    grid = qml_app.find("projectsGrid")
    assert grid is not None
    cards = [c for c in grid.property("contentItem").childItems() if c.objectName() == "projectCardCell"]

    assert grid.property("count") >= 60
    assert 0 < len(cards) < 45
    assert qml_app.warnings == []


def test_completed_chart_when_tab_selected_should_be_created(qml_app: QmlApp) -> None:
    qml_app.go("analytics")
    loader = qml_app.find("completedChartLoader")
    trend = qml_app.find("trendChart")
    assert loader is not None and trend is not None
    assert loader.property("item") is None

    trend.setProperty("mode", "completed")
    settle()

    assert loader.property("item") is not None
    assert qml_app.warnings == []


def _find_all_items(item: QQuickItem, predicate: object) -> list[QQuickItem]:
    found: list[QQuickItem] = []
    if predicate(item):  # type: ignore[operator]
        found.append(item)
    for child in item.childItems():
        found.extend(_find_all_items(child, predicate))
    return found


def test_project_subitem_dialogs_should_mount_outside_split_view_without_shrinking_detail_panel(
    qml_app: QmlApp,
) -> None:
    project = qml_app.container.services.project.create_project("ModalYerlesim")
    qml_app.go("projects")
    pvm = qml_app.bridges["projectViewModel"]
    pvm.loadProjects()  # type: ignore[attr-defined]
    settle()
    pvm.selectProject(project.id)  # type: ignore[attr-defined]
    settle()

    projects_view = qml_app.loader("projects").property("item")
    panel = qml_app.find("projectDetailPanel")
    assert projects_view is not None and panel is not None
    split_content = panel.parentItem()
    assert split_content is not None
    initial_split_count = len(split_content.childItems())
    initial_panel_width = panel.width()

    for tab, dialog_name in ((2, "addDecisionDialog"), (3, "addNoteDialog"), (4, "addResourceDialog"), (5, "addOutputDialog")):
        panel.setProperty("currentTab", tab)
        settle()
        qml_app.find(f"projectTabLoader_{tab}").property("item").addRequested.emit()  # type: ignore[union-attr]
        settle()
        dialog = qml_app.find(dialog_name)
        assert dialog is not None and dialog.property("visible")
        assert dialog.parentItem() is projects_view
        assert len(split_content.childItems()) == initial_split_count
        assert panel.width() == initial_panel_width
        dialog.close()  # type: ignore[attr-defined]
        settle()

    assert qml_app.warnings == []


def test_dialogs_when_enter_pressed_in_textarea_should_submit_and_shift_enter_should_insert_newline(
    qml_app: QmlApp,
) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    qml_app.window.requestActivate()
    project = qml_app.container.services.project.create_project("EnterKayit")
    pvm = qml_app.bridges["projectViewModel"]
    subitems = qml_app.bridges["projectSubitemsViewModel"]
    tvm = qml_app.bridges["taskViewModel"]
    tdvm = qml_app.bridges["taskDialogViewModel"]
    idvm = qml_app.bridges["ideaDialogViewModel"]

    qml_app.go("projects")
    pvm.loadProjects()  # type: ignore[attr-defined]
    settle()
    pvm.selectProject(project.id)  # type: ignore[attr-defined]
    settle()
    panel = qml_app.find("projectDetailPanel")
    assert panel is not None

    # ProjectNoteDialog: Shift+Enter -> newline, Enter -> save & close
    panel.setProperty("currentTab", 3)
    settle()
    qml_app.find("projectTabLoader_3").property("item").addRequested.emit()  # type: ignore[union-attr]
    settle()
    note_dlg = qml_app.find("addNoteDialog")
    assert note_dlg is not None
    note_edits = _find_all_items(note_dlg, lambda it: "TextEdit" in it.metaObject().className())
    note_edits[0].setProperty("text", "Başlık")
    note_edits[1].setProperty("text", "Satır1")
    note_edits[1].setProperty("cursorPosition", 6)
    note_edits[1].forceActiveFocus()
    settle()
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    settle()
    assert note_dlg.isVisible()
    assert "\n" in note_edits[1].property("text")
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return)
    settle()
    assert not note_dlg.isVisible()
    assert len(subitems.selectedNotes) == 1  # type: ignore[attr-defined]

    # ProjectDecisionDialog: Enter in textarea -> save & close
    panel.setProperty("currentTab", 2)
    settle()
    qml_app.find("projectTabLoader_2").property("item").addRequested.emit()  # type: ignore[union-attr]
    settle()
    dec_dlg = qml_app.find("addDecisionDialog")
    assert dec_dlg is not None
    dec_edits = _find_all_items(dec_dlg, lambda it: "TextEdit" in it.metaObject().className())
    dec_edits[0].setProperty("text", "Karar Başlığı")
    dec_edits[1].setProperty("text", "Karar Metni")
    dec_edits[1].forceActiveFocus()
    settle()
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return)
    settle()
    assert not dec_dlg.isVisible()
    assert len(subitems.selectedDecisions) == 1  # type: ignore[attr-defined]

    # ProjectDialog: Enter in description textarea -> save & close
    pvm.openCreateDialog()  # type: ignore[attr-defined]
    settle()
    proj_dlg = qml_app.find("projectDialogLoader").property("item")  # type: ignore[union-attr]
    proj_edits = _find_all_items(proj_dlg, lambda it: "TextEdit" in it.metaObject().className())
    proj_edits[0].setProperty("text", "Enter Proje")
    proj_edits[1].setProperty("text", "Açıklama")
    proj_edits[1].forceActiveFocus()
    settle()
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return)
    settle()
    assert not pvm.isDialogOpen  # type: ignore[attr-defined]

    # TaskDialog: Enter in description textarea -> save & close
    qml_app.go("tasks")
    tvm.selectProject(project.id)  # type: ignore[attr-defined]
    settle()
    tdvm.openCreateDialog(0)  # type: ignore[attr-defined]
    settle()
    task_dlg = qml_app.find("taskDialogLoader").property("item")  # type: ignore[union-attr]
    task_edits = _find_all_items(task_dlg, lambda it: "TextEdit" in it.metaObject().className())
    task_edits[0].setProperty("text", "Enter Görev")
    task_edits[1].setProperty("text", "Açıklama")
    task_edits[1].forceActiveFocus()
    settle()
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return)
    settle()
    assert not tdvm.isDialogOpen  # type: ignore[attr-defined]

    # IdeaDialog: Enter in problem textarea -> save & close
    qml_app.go("ideas")
    idvm.openCreateDialog()  # type: ignore[attr-defined]
    settle()
    idea_dlg = qml_app.find("ideaDialogLoader").property("item")  # type: ignore[union-attr]
    idea_edits = _find_all_items(idea_dlg, lambda it: "TextEdit" in it.metaObject().className())
    idea_edits[0].setProperty("text", "Enter Fikir")
    idea_edits[2].setProperty("text", "Problem")
    idea_edits[2].forceActiveFocus()
    settle()
    QTest.keyClick(qml_app.window, Qt.Key.Key_Return)
    settle()
    assert not idvm.isDialogOpen  # type: ignore[attr-defined]
    assert qml_app.warnings == []


def test_sidebar_nav_list_should_not_steal_clicks_and_rapid_switch_should_skip_intermediate_pages(
    qml_app: QmlApp,
) -> None:
    nav_list = qml_app.find("sidebarNavList")
    assert nav_list is not None
    assert nav_list.property("interactive") is False

    nav = qml_app.bridges["navBridge"]
    nav.navigateTo("projects")  # type: ignore[attr-defined]
    nav.navigateTo("ideas")  # type: ignore[attr-defined]
    nav.navigateTo("tasks")  # type: ignore[attr-defined]
    settle()

    assert qml_app.loader("tasks").property("item") is not None
    assert qml_app.loader("projects").property("item") is None
    assert qml_app.loader("ideas").property("item") is None
    assert qml_app.warnings == []


def test_task_and_idea_dialogs_should_load_lazily_and_fill_edit_form(qml_app: QmlApp) -> None:
    project = qml_app.container.services.project.create_project("TembelDiyalog")
    task = qml_app.container.services.task.create_task(project.id, "Kayıtlı Görev")
    idea = qml_app.container.services.idea.create_idea("Kayıtlı Fikir")

    qml_app.go("tasks")
    qml_app.bridges["taskViewModel"].selectProject(project.id)  # type: ignore[attr-defined]
    settle()
    assert qml_app.find("taskDialogLoader").property("item") is None  # type: ignore[union-attr]

    tdvm = qml_app.bridges["taskDialogViewModel"]
    tdvm.openEditDialog(task.id)  # type: ignore[attr-defined]
    settle()
    task_dlg = qml_app.find("taskDialogLoader").property("item")  # type: ignore[union-attr]
    assert task_dlg is not None
    task_edits = _find_all_items(task_dlg, lambda it: "TextEdit" in it.metaObject().className())
    assert task_edits[0].property("text") == "Kayıtlı Görev"
    tdvm.closeDialog()  # type: ignore[attr-defined]
    settle()
    assert qml_app.find("taskDialogLoader").property("item") is None  # type: ignore[union-attr]

    qml_app.go("ideas")
    qml_app.bridges["ideaViewModel"].loadIdeas()  # type: ignore[attr-defined]
    settle()
    assert qml_app.find("ideaDialogLoader").property("item") is None  # type: ignore[union-attr]

    idvm = qml_app.bridges["ideaDialogViewModel"]
    idvm.openEditDialog(idea.id)  # type: ignore[attr-defined]
    settle()
    idea_dlg = qml_app.find("ideaDialogLoader").property("item")  # type: ignore[union-attr]
    assert idea_dlg is not None
    idea_edits = _find_all_items(idea_dlg, lambda it: "TextEdit" in it.metaObject().className())
    assert idea_edits[0].property("text") == "Kayıtlı Fikir"
    idvm.closeDialog()  # type: ignore[attr-defined]
    settle()
    assert qml_app.find("ideaDialogLoader").property("item") is None  # type: ignore[union-attr]
    assert qml_app.warnings == []
