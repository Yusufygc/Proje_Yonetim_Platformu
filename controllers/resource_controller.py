from typing import Any

from PySide6.QtCore import QObject, Signal

from controllers.error_handling import reports_errors
from services.resource_service import ResourceService


class ResourceController(QObject):
    """Proje Kaynakları için olay ve sinyal yönetimi."""

    resources_loaded = Signal(list)
    resource_created = Signal(object)
    resource_updated = Signal(object)
    resource_deleted = Signal(int)
    error_occurred = Signal(str)

    def __init__(self, service: ResourceService) -> None:
        super().__init__()
        self._service = service

    @reports_errors("Kaynaklar yüklenirken hata oluştu.", fallback=False)
    def load_project_resources(self, project_id: int) -> bool:
        resources = self._service.get_project_resources(project_id)
        self.resources_loaded.emit(resources)
        return True

    @reports_errors("Kaynak oluşturulurken hata oluştu.", fallback=False)
    def create_resource(self, project_id: int, title: str, url: str, **kwargs: Any) -> bool:
        resource = self._service.create_resource(project_id, title, url, **kwargs)
        self.resource_created.emit(resource)
        return True

    @reports_errors("Kaynak güncellenirken hata oluştu.", fallback=False)
    def update_resource(self, resource_id: int, **kwargs: Any) -> bool:
        resource = self._service.update_resource(resource_id, **kwargs)
        self.resource_updated.emit(resource)
        return True

    @reports_errors("Kaynak silinirken hata oluştu.", fallback=False)
    def delete_resource(self, resource_id: int) -> bool:
        self._service.delete_resource(resource_id)
        self.resource_deleted.emit(resource_id)
        return True
