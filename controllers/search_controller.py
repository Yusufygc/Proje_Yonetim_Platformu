"""
SearchController - UI ile SearchService arasındaki haberleşmeyi sağlar.
"""

from PySide6.QtCore import QObject, Signal

from controllers.error_handling import reports_errors
from services.search_service import SearchService


class SearchController(QObject):
    # Dict dönecek {"projects": [...], "tasks": [...], "ideas": [...]}
    search_completed = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, service: SearchService) -> None:
        super().__init__()
        self._service = service

    @reports_errors("Arama sırasında hata oluştu.", fallback=False)
    def perform_search(self, query: str) -> bool:
        results = self._service.search_all(query)
        self.search_completed.emit(results)
        return True
