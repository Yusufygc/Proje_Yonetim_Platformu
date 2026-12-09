"""Aşama iş kuralları/controller'ı, konuşma servisi ve tema tercihleri için kapsama boşluğu testleri."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QSettings

from controllers.stage_controller import StageController
from core.events.event_bus import EventBus
from core.exceptions.speech_exceptions import SpeechModelNotFoundError
from core.exceptions.stage_exceptions import StageNotFoundError, StageValidationError
from core.managers.preference_manager import ThemePreferences
from domain.enums.project_status import ProjectStatus
from domain.enums.stage_status import StageStatus
from infrastructure.database.db_manager import DatabaseManager
from infrastructure.repositories.activity_log_repository import ActivityLogRepository
from infrastructure.repositories.project_repository import ProjectRepository
from infrastructure.repositories.project_tag_repository import ProjectTagRepository
from infrastructure.repositories.stage_repository import StageRepository
from infrastructure.repositories.task_repository import TaskRepository
from infrastructure.repositories.workflow_stage_repository import WorkflowStageRepository
from services.project_service import ProjectService
from services.speech import speech_to_text_service as speech
from services.stage_service import StageService


@pytest.fixture
def stack() -> dict[str, Any]:
    DatabaseManager._instance = None
    db = DatabaseManager.instance("sqlite:///:memory:")
    db.run_migrations()
    activity = ActivityLogRepository(db)
    projects = ProjectRepository(db)
    stages = StageService(StageRepository(db), WorkflowStageRepository(db), activity, project_repository=projects)
    project_service = ProjectService(projects, stages, activity, ProjectTagRepository(db), TaskRepository(db))
    return {"stages": stages, "projects": project_service, "projects_repo": projects}


def test_complete_stage_when_stage_not_active_should_raise_validation_error(stack: dict[str, Any]) -> None:
    project = stack["projects"].create_project("Aşama Kuralı")
    second = stack["stages"].get_stages(project.id)[1]
    with pytest.raises(StageValidationError):
        stack["stages"].complete_stage(second.id)


def test_activate_stage_when_another_stage_active_should_raise_validation_error(stack: dict[str, Any]) -> None:
    project = stack["projects"].create_project("Çift Aktif")
    second = stack["stages"].get_stages(project.id)[1]
    with pytest.raises(StageValidationError):
        stack["stages"].activate_stage(second.id)


def test_get_stage_when_missing_should_raise_not_found(stack: dict[str, Any]) -> None:
    with pytest.raises(StageNotFoundError):
        stack["stages"].get_stage(99999)


def test_create_default_stages_when_called_twice_should_not_duplicate(stack: dict[str, Any]) -> None:
    project = stack["projects"].create_project("Tekrar")
    before = len(stack["stages"].get_stages(project.id))
    again = stack["stages"].create_default_stages(project.id)
    assert len(again) == before == len(stack["stages"].get_stages(project.id))


def test_complete_stage_when_last_stage_done_should_complete_project(stack: dict[str, Any]) -> None:
    project = stack["projects"].create_project("Bitiş")
    for _ in stack["stages"].get_stages(project.id):
        active = next(s for s in stack["stages"].get_stages(project.id) if s.status == StageStatus.ACTIVE.value)
        stack["stages"].complete_stage(active.id)
    refreshed = stack["projects_repo"].get_by_id(project.id)
    assert refreshed.status == ProjectStatus.COMPLETED.value
    assert refreshed.progress_percent == 100


def test_stage_controller_when_business_error_should_emit_message_and_return_false(stack: dict[str, Any]) -> None:
    bus = EventBus()
    controller = StageController(stack["stages"], bus)
    messages: list[str] = []
    controller.error_occurred.connect(messages.append)
    assert controller.complete_stage(99999) is False
    assert messages


def test_stage_controller_when_stage_completed_should_publish_events(stack: dict[str, Any]) -> None:
    bus = EventBus()
    controller = StageController(stack["stages"], bus)
    seen: list[str] = []
    bus.subscribe("stage.completed", lambda **_: seen.append("stage.completed"))
    bus.subscribe("project.updated", lambda **_: seen.append("project.updated"))
    project = stack["projects"].create_project("Olay")
    active = next(s for s in stack["stages"].get_stages(project.id) if s.status == StageStatus.ACTIVE.value)
    assert controller.complete_stage(active.id) is True
    assert seen == ["stage.completed", "project.updated"]


def test_speech_service_when_model_dir_missing_should_raise_model_not_found(tmp_path: Path) -> None:
    service = speech.SpeechToTextService(tmp_path / "yok")
    with pytest.raises(SpeechModelNotFoundError):
        service.ensure_loaded()


def test_speech_service_when_recognizer_requested_before_load_should_raise(tmp_path: Path) -> None:
    service = speech.SpeechToTextService(tmp_path)
    with pytest.raises(SpeechModelNotFoundError):
        service.create_recognizer()


def test_windows_short_path_when_not_windows_should_return_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(speech.sys, "platform", "linux")
    assert speech._windows_short_path("C:/Kullanıcı/çğ") == "C:/Kullanıcı/çğ"


def test_windows_short_path_when_path_missing_should_return_unchanged() -> None:
    missing = "Z:/olmayan/klasör/çğış"
    assert speech._windows_short_path(missing) == missing


def test_theme_preferences_when_no_mode_saved_should_derive_from_theme(tmp_path: Path) -> None:
    prefs = ThemePreferences(QSettings(str(tmp_path / "t.ini"), QSettings.Format.IniFormat))
    prefs.save_theme("light")
    assert prefs.load_active_mode() == "light"
    prefs.save_active_mode("dark")
    assert prefs.load_active_mode() == "dark"


def test_theme_preferences_when_defaults_should_use_dark_and_light_slots(tmp_path: Path) -> None:
    prefs = ThemePreferences(QSettings(str(tmp_path / "d.ini"), QSettings.Format.IniFormat))
    assert prefs.load_theme() == "dark"
    assert prefs.load_dark_slot() == "dark"
    assert prefs.load_light_slot() == "light"
