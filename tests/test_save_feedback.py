"""Kayıt akışı regresyonları: benzersiz slug, hata/başarı geri bildirimi ve controller hata dekoratörü."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication
from sqlalchemy.exc import IntegrityError

from app.di_container import DIContainer
from controllers.error_handling import reports_errors
from core.exceptions.project_exceptions import ProjectValidationError
from infrastructure.database.db_manager import DatabaseManager
from presentation.viewmodels.archive_viewmodel import ArchiveViewModel
from presentation.viewmodels.idea_dialog_viewmodel import IdeaDialogViewModel
from presentation.viewmodels.idea_viewmodel import IdeaViewModel
from presentation.viewmodels.project_viewmodel import ProjectViewModel
from services.idea_service import IdeaService


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    return app if isinstance(app, QApplication) else QApplication([])


@pytest.fixture
def container(tmp_path: Path) -> DIContainer:
    DatabaseManager._instance = None
    DIContainer._instance = None
    db = DatabaseManager.instance(f"sqlite:///{tmp_path / 'feedback.db'}")
    db.create_all_tables()
    c = DIContainer.instance()
    c.bootstrap()
    return c


class _Toasts:
    """EventBus `toast.show` olaylarını (tür, mesaj) olarak toplar."""

    def __init__(self, container: DIContainer) -> None:
        self.items: list[tuple[str, str]] = []
        container.event_bus.subscribe("toast.show", self._collect)

    def _collect(self, message: str = "", type_: str = "info", **_: Any) -> None:
        self.items.append((type_, message))

    def types(self) -> list[str]:
        # QML iki adı da hata olarak çizer ("danger" / "error"); testler hangisinin seçildiğine bağlı kalmaz.
        return ["error" if kind in ("error", "danger") else kind for kind, _ in self.items]


# ── Benzersiz slug ──────────────────────────────────────────────────────────


def test_create_project_when_title_repeats_should_add_numeric_suffix_to_slug(container: DIContainer) -> None:
    service = container.services.project

    first = service.create_project("Web Sitesi")
    second = service.create_project("Web Sitesi")
    third = service.create_project("Web Sitesi")

    assert [first.slug, second.slug, third.slug] == ["web-sitesi", "web-sitesi-2", "web-sitesi-3"]


def test_create_project_when_title_has_only_symbols_should_use_fallback_slug(container: DIContainer) -> None:
    service = container.services.project

    first = service.create_project("!!!")
    second = service.create_project("???")

    assert [first.slug, second.slug] == ["proje", "proje-2"]


def test_create_project_when_title_has_turkish_capitals_should_lowercase_by_turkish_rules(
    container: DIContainer,
) -> None:
    project = container.services.project.create_project("IŞIK İzleme")

    assert project.slug == "ışık-izleme"


def test_create_project_when_same_slug_belongs_to_archived_project_should_still_be_unique(
    container: DIContainer,
) -> None:
    service = container.services.project
    first = service.create_project("Arşivlik")
    service.archive_project(first.id)

    second = service.create_project("Arşivlik")

    assert second.slug == "arşivlik-2"


# ── Controller hata dekoratörü ──────────────────────────────────────────────


class _Dummy(QObject):
    error_occurred = Signal(str)

    @reports_errors("genel mesaj", fallback=False)
    def run(self, error: Exception | None) -> bool:
        if error is not None:
            raise error
        return True


@pytest.fixture
def dummy(qapp: QApplication) -> tuple[_Dummy, list[str]]:
    obj = _Dummy()
    errors: list[str] = []
    obj.error_occurred.connect(errors.append)
    return obj, errors


def test_reports_errors_when_call_succeeds_should_return_result_and_stay_silent(
    dummy: tuple[_Dummy, list[str]],
) -> None:
    obj, errors = dummy

    assert obj.run(None) is True
    assert errors == []


def test_reports_errors_when_business_error_should_emit_message_without_error_code(
    dummy: tuple[_Dummy, list[str]],
) -> None:
    obj, errors = dummy

    assert obj.run(ProjectValidationError("Başlık boş olamaz.")) is False
    assert errors == ["Başlık boş olamaz."]


def test_reports_errors_when_value_error_should_emit_its_text(dummy: tuple[_Dummy, list[str]]) -> None:
    obj, errors = dummy

    assert obj.run(ValueError("geçersiz değer")) is False
    assert errors == ["geçersiz değer"]


def test_reports_errors_when_database_error_should_emit_generic_message_not_sql_detail(
    dummy: tuple[_Dummy, list[str]],
) -> None:
    obj, errors = dummy

    assert obj.run(IntegrityError("INSERT INTO secret_table", {}, Exception("ayrıntı"))) is False
    assert errors == ["genel mesaj"]


def test_reports_errors_when_unexpected_error_should_propagate_to_global_hook(
    dummy: tuple[_Dummy, list[str]],
) -> None:
    obj, errors = dummy

    with pytest.raises(RuntimeError):
        obj.run(RuntimeError("programlama hatası"))
    assert errors == []


# ── Kayıt sonrası geri bildirim ─────────────────────────────────────────────


def test_save_project_when_saved_should_toast_success_close_dialog_and_reload(
    qapp: QApplication, container: DIContainer
) -> None:
    ArchiveViewModel(container, parent=qapp)
    viewmodel = ProjectViewModel(container, parent=qapp)
    toasts = _Toasts(container)

    viewmodel.openCreateDialog()
    viewmodel.saveProject({"title": "Yeni Proje"})

    assert toasts.types() == ["success"]
    assert not viewmodel.isDialogOpen


def test_save_project_when_title_too_long_should_toast_only_error_and_keep_dialog_open(
    qapp: QApplication, container: DIContainer
) -> None:
    ArchiveViewModel(container, parent=qapp)  # proje controller hatalarını toast'a çeviren köprü
    viewmodel = ProjectViewModel(container, parent=qapp)
    toasts = _Toasts(container)

    viewmodel.openCreateDialog()
    viewmodel.saveProject({"title": "x" * 256})

    assert toasts.types() == ["error"]
    assert "[PROJECT_VALIDATION_ERROR]" not in toasts.items[0][1]
    assert viewmodel.isDialogOpen


def test_save_idea_when_service_fails_should_toast_only_error_and_keep_dialog_open(
    qapp: QApplication, container: DIContainer, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(self: IdeaService, *_: Any, **__: Any) -> None:
        raise ValueError("Fikir kaydedilemedi.")

    monkeypatch.setattr(IdeaService, "create_idea", _boom)
    idea_vm = IdeaViewModel(container, parent=qapp)
    dialog = IdeaDialogViewModel(container, idea_vm, parent=qapp)
    toasts = _Toasts(container)

    dialog.openCreateDialog()
    dialog.saveIdea({"title": "Fikir"})

    assert toasts.types() == ["error"]
    assert dialog.isDialogOpen
