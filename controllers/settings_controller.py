"""
Settings Controller - Ayarlar sayfasındaki dışa aktarma işlemini yönetir.
"""

from PySide6.QtCore import QObject, Signal

from controllers.error_handling import reports_errors
from services.export_service import ExportService


class SettingsController(QObject):
    export_completed = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, service: ExportService) -> None:
        super().__init__()
        self._service = service

    @reports_errors("Dışa aktarma sırasında hata oluştu.", fallback=False)
    def export_to_json(self, target_path: str) -> bool:
        self._service.export_to_json(target_path)
        self.export_completed.emit(target_path)
        return True
