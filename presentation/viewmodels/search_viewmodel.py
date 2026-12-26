"""QML Küresel Arama ViewModel'i (SearchViewModel)."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Optional

from PySide6.QtCore import Property, QObject, Signal, Slot

from core.events.app_events import PROJECT_DETAIL_REQUESTED, TASK_FOCUS_REQUESTED
from presentation.utils.i18n import tr
from presentation.viewmodels.navigation_bridge import NavigationBridge
from presentation.viewmodels.qt_properties import variant_list_property

if TYPE_CHECKING:
    from app.di_container import DIContainer

logger = logging.getLogger(__name__)

_TYPE_META = {
    "project": {"key": "type_project", "default": "Proje", "icon": "folder", "color": "#6366F1"},
    "task": {"key": "type_task", "default": "Görev", "icon": "check-square", "color": "#10B981"},  # l10n: data
    "idea": {"key": "type_idea", "default": "Fikir", "icon": "lightbulb", "color": "#F59E0B"},
}


class SearchViewModel(QObject):
    """Küresel tam metin arama köprüsü."""

    resultsChanged = Signal()
    queryChanged = Signal()

    def __init__(
        self,
        container: DIContainer,
        nav_bridge: NavigationBridge,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent=parent)
        self._container = container
        self._controller = container.search_controller
        self._event_bus = container.event_bus
        self._nav_bridge = nav_bridge

        self._query: str = ""
        self._results: list[dict[str, Any]] = []
        self._is_searching: bool = False

        self._connect_signals()

    def _connect_signals(self) -> None:
        self._controller.search_completed.connect(self._on_search_completed)
        self._controller.error_occurred.connect(self._on_error)

    # ── Slots ──────────────────────────────────────────────────────────────

    @Slot(str)
    def search(self, query: str) -> None:
        self._query = query
        self.queryChanged.emit()
        cleaned = query.strip()
        if len(cleaned) < 2:
            self._results.clear()
            self._is_searching = False
            self.resultsChanged.emit()
            return

        self._is_searching = True
        self.resultsChanged.emit()
        self._controller.perform_search(cleaned)

    @Slot()
    def clear(self) -> None:
        self._query = ""
        self._results.clear()
        self._is_searching = False
        self.queryChanged.emit()
        self.resultsChanged.emit()

    @Slot(str, int)
    def selectItem(self, type_str: str, item_id: int) -> None:
        matched = next(
            (item for item in self._results if item["type"] == type_str and item["id"] == item_id),
            None,
        )
        project_id = int(matched.get("projectId", 0)) if matched is not None else 0
        self._nav_bridge.closeSearch()
        if type_str == "project":
            self._nav_bridge.navigateTo("projects")
            if self._event_bus:
                self._event_bus.publish(PROJECT_DETAIL_REQUESTED, project_id=item_id)
        elif type_str == "task":
            self._nav_bridge.navigateTo("tasks")
            if self._event_bus and project_id > 0:
                self._event_bus.publish(
                    TASK_FOCUS_REQUESTED, project_id=project_id, task_id=item_id
                )
        elif type_str == "idea":
            self._nav_bridge.navigateTo("ideas")

    @Slot(int, str, result=bool)
    def quickCreateTask(self, project_id: int, title: str) -> bool:
        """Komut paletinden seçili projeye hızlı görev ekler."""
        cleaned = title.strip()
        if not cleaned or project_id <= 0:
            return False
        created = self._container.task_controller.create_task(project_id, cleaned)
        if created is None:
            return False
        if self._event_bus:
            self._event_bus.publish(
                "toast.show",
                message=tr("quick_task_created_toast", "Görev eklendi"),
                type_="success",
            )
        return True

    @Slot(str, result=bool)
    def quickCreateIdea(self, title: str) -> bool:
        """Komut paletinden fikir havuzuna hızlı fikir ekler."""
        cleaned = title.strip()
        if not cleaned:
            return False
        ok = self._container.idea_controller.create_idea(cleaned)
        if not ok:
            return False
        if self._event_bus:
            self._event_bus.publish(
                "toast.show",
                message=tr("quick_idea_created_toast", "Fikir eklendi"),
                type_="success",
            )
        return True

    def _on_search_completed(self, raw_results: dict[str, list[dict[str, Any]]]) -> None:
        self._is_searching = False
        items: list[dict[str, Any]] = []

        for category, type_code in [("projects", "project"), ("tasks", "task"), ("ideas", "idea")]:
            meta = _TYPE_META.get(type_code, {"key": type_code, "default": type_code, "icon": "file", "color": "#6B7280"})
            for r in raw_results.get(category, []):
                items.append({
                    "id": r["id"],
                    "projectId": int(r.get("project_id", 0)),
                    "title": r.get("title", ""),
                    "description": r.get("description", ""),
                    "type": type_code,
                    "typeLabel": tr(meta["key"], meta["default"]),
                    "icon": meta["icon"],
                    "color": meta["color"],
                })

        self._results = items
        self.resultsChanged.emit()

    def _on_error(self, message: str) -> None:
        self._is_searching = False
        self.resultsChanged.emit()
        if self._event_bus:
            self._event_bus.publish("toast.show", message=message, type_="error")

    # ── Properties ──────────────────────────────────────────────────────────

    @Property(str, notify=queryChanged)
    def query(self) -> str:
        return self._query

    @variant_list_property(notify=resultsChanged)
    def results(self) -> list[dict[str, Any]]:
        return self._results

    @Property(int, notify=resultsChanged)
    def count(self) -> int:
        return len(self._results)

    @Property(bool, notify=resultsChanged)
    def isSearching(self) -> bool:
        return self._is_searching
