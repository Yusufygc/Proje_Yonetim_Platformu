"""Aşama iş kuralları/controller'ı, konuşma servisi ve tema tercihleri için kapsama boşluğu testleri."""
from __future__ import annotations

import io
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from PySide6.QtCore import QSettings

from controllers.stage_controller import StageController
from core.events.event_bus import EventBus
from core.exceptions.speech_exceptions import (
    SpeechDownloadCancelledError,
    SpeechModelNotFoundError,
)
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
from services.speech import model_downloader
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


def test_complete_stage_when_progressed_step_by_step_should_update_progress_percent_each_time(
    stack: dict[str, Any],
) -> None:
    from services.task_service import TaskService

    project = stack["projects"].create_project("Aşama İlerleme")
    tasks = TaskService(TaskRepository(stack["projects_repo"]._db), stack["projects"])

    first = next(s for s in stack["stages"].get_stages(project.id) if s.status == StageStatus.ACTIVE.value)
    stack["stages"].complete_stage(first.id)
    assert stack["projects_repo"].get_by_id(project.id).progress_percent == 12

    second = next(s for s in stack["stages"].get_stages(project.id) if s.status == StageStatus.ACTIVE.value)
    stack["stages"].complete_stage(second.id)
    assert stack["projects_repo"].get_by_id(project.id).progress_percent == 25

    task = tasks.create_task(project.id, "Tamamlanan Görev")
    tasks.update_task(task.id, status="DONE")
    assert stack["projects_repo"].get_by_id(project.id).progress_percent == 25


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


def test_speech_service_when_model_file_missing_should_raise_model_not_found(tmp_path: Path) -> None:
    service = speech.SpeechToTextService(tmp_path / "yok.bin")
    with pytest.raises(SpeechModelNotFoundError):
        service.ensure_loaded()


def test_speech_service_when_transcribe_before_load_should_raise(tmp_path: Path) -> None:
    service = speech.SpeechToTextService(tmp_path / "ggml-large-v3-turbo-q5_0.bin")
    audio = np.ones(speech.SAMPLE_RATE, dtype=np.float32) * 0.1
    with pytest.raises(SpeechModelNotFoundError):
        service.transcribe(audio)


def test_speech_service_when_audio_is_silent_should_return_empty_without_calling_model(tmp_path: Path) -> None:
    class FakeModel:
        def __init__(self) -> None:
            self.called = False

        def transcribe(self, *_args: Any, **_kwargs: Any) -> list[Any]:
            self.called = True
            return [SimpleNamespace(text="halüsinasyon")]

    fake = FakeModel()
    service = speech.SpeechToTextService(tmp_path / "m.bin")
    service._model = fake
    silent = np.zeros(speech.SAMPLE_RATE, dtype=np.float32)
    assert service.transcribe(silent) == ""
    assert fake.called is False


def _speech_wave(seconds: float, rms: float = 0.05) -> np.ndarray:
    """Konuşma bandında (300/700/1200 Hz harmonik) sentetik test sinyali üretir."""
    t = np.arange(int(speech.SAMPLE_RATE * seconds), dtype=np.float32) / speech.SAMPLE_RATE
    wave = (
        np.sin(2.0 * np.pi * 300.0 * t)
        + 0.6 * np.sin(2.0 * np.pi * 700.0 * t)
        + 0.4 * np.sin(2.0 * np.pi * 1200.0 * t)
    ).astype(np.float32)
    current_rms = float(np.sqrt(np.mean(wave * wave)))
    return np.ascontiguousarray(wave * (rms / current_rms), dtype=np.float32)


def test_speech_service_when_transcribed_should_join_segments_and_strip_non_speech(tmp_path: Path) -> None:
    class FakeModel:
        def transcribe(self, *_args: Any, **_kwargs: Any) -> list[Any]:
            return [
                SimpleNamespace(text="[Müzik]", probability=0.9),
                SimpleNamespace(text=" Merhaba dünya. ", probability=0.9),
                SimpleNamespace(text="(alkış)", probability=0.9),
                SimpleNamespace(text="Görev eklendi.", probability=0.9),
            ]

    service = speech.SpeechToTextService(tmp_path / "m.bin")
    service._model = FakeModel()
    loud = _speech_wave(1.0, rms=0.05)
    assert service.transcribe(loud) == "Merhaba dünya. Görev eklendi."


def test_speech_service_when_fallback_dir_has_model_should_resolve_it(tmp_path: Path) -> None:
    primary = tmp_path / "primary" / "ggml-test.bin"
    fallback_dir = tmp_path / "fallback"
    fallback_dir.mkdir()
    fallback_model = fallback_dir / "ggml-test.bin"
    fallback_model.write_bytes(b"bin")
    service = speech.SpeechToTextService(primary, fallback_dirs=(fallback_dir,))
    assert service.resolve_existing_model() == fallback_model
    assert service.is_model_available() is True


def test_compute_audio_ctx_when_duration_varies_should_bucket_or_use_full_window() -> None:
    assert speech._compute_audio_ctx(speech.SAMPLE_RATE * 1) == 512
    assert speech._compute_audio_ctx(speech.SAMPLE_RATE * 5) == 512
    assert speech._compute_audio_ctx(speech.SAMPLE_RATE * 9) == 640
    assert speech._compute_audio_ctx(speech.SAMPLE_RATE * 25) == 0


def test_speech_service_when_fast_preview_should_forward_preview_params(tmp_path: Path) -> None:
    captured: list[dict[str, Any]] = []

    class FakeModel:
        def transcribe(self, _audio: Any, **kwargs: Any) -> list[Any]:
            captured.append(dict(kwargs))
            return [SimpleNamespace(text="Merhaba", probability=0.9)]

    service = speech.SpeechToTextService(tmp_path / "m.bin")
    service._model = FakeModel()
    audio = _speech_wave(2.0, rms=0.05)

    assert service.transcribe(audio, fast_preview=True) == "Merhaba"
    assert service.transcribe(audio, fast_preview=False) == "Merhaba"

    preview_params, final_params = captured
    assert preview_params["audio_ctx"] == 512
    assert preview_params["max_tokens"] == 96
    assert preview_params["greedy"] == {"best_of": 1}
    assert final_params["audio_ctx"] == 512
    assert final_params["max_tokens"] == 128
    assert final_params["greedy"] == {"best_of": 2}
    for params in captured:
        assert params["single_segment"] is False
        assert params["temperature"] == 0.0
        assert params["temperature_inc"] == 0.2
        assert params["entropy_thold"] == 2.2
        assert params["logprob_thold"] == -1.0
        assert params["no_speech_thold"] == 0.6
        assert params["extract_probability"] is True
        assert "abort_callback" not in params


def test_speech_service_when_switch_model_should_unload_and_update_target(tmp_path: Path) -> None:
    first_path = tmp_path / "ggml-large-v3-turbo-q5_0.bin"
    second_path = tmp_path / "ggml-small-q5_1.bin"
    service = speech.SpeechToTextService(first_path, download_url="https://huggingface.co/a")
    service._model = object()

    service.switch_model(second_path, "https://huggingface.co/b")

    assert service.is_loaded() is False
    assert service._model_path == second_path
    assert service._download_url == "https://huggingface.co/b"


def test_speech_service_when_switch_model_during_inference_should_defer_without_blocking(tmp_path: Path) -> None:
    first_path = tmp_path / "ggml-large-v3-turbo-q5_0.bin"
    second_path = tmp_path / "ggml-small-q5_1.bin"
    service = speech.SpeechToTextService(first_path, download_url="https://huggingface.co/a")

    class FakeModel:
        def transcribe(self, *_args: Any, **_kwargs: Any) -> list[Any]:
            service.switch_model(second_path, "https://huggingface.co/b")
            return [SimpleNamespace(text="Merhaba", probability=0.9)]

    service._model = FakeModel()
    result = service.transcribe(_speech_wave(1.5, rms=0.05))

    assert result == "Merhaba"
    assert service.is_loaded() is False
    assert service._model_path == second_path
    assert service._download_url == "https://huggingface.co/b"


def test_trim_silence_when_padded_with_silence_should_keep_speech_plus_margin() -> None:
    silence = np.zeros(speech.SAMPLE_RATE * 3, dtype=np.float32)
    voice = np.ones(speech.SAMPLE_RATE, dtype=np.float32) * 0.05
    padded = np.concatenate([silence, voice, silence])
    trimmed = speech._trim_silence(padded)
    # 1.0 sn konuşma + baş/sonda 0.2 sn pay = 1.4 sn
    assert trimmed.size == int(speech.SAMPLE_RATE * 1.4)
    all_silent = np.zeros(speech.SAMPLE_RATE, dtype=np.float32)
    assert speech._trim_silence(all_silent).size == 0


def test_speech_service_when_low_energy_hallucination_should_be_filtered(tmp_path: Path) -> None:
    class FakeModel:
        def transcribe(self, *_args: Any, **_kwargs: Any) -> list[Any]:
            return [SimpleNamespace(text="Teşekkür ederim.", probability=0.85)]

    service = speech.SpeechToTextService(tmp_path / "m.bin")
    service._model = FakeModel()
    weak_speech = _speech_wave(1.0, rms=0.004)
    assert service.transcribe(weak_speech) == ""
    clear_speech = _speech_wave(1.0, rms=0.05)
    assert service.transcribe(clear_speech) == "Teşekkür ederim."


def test_speech_service_when_hallucination_or_low_probability_should_be_filtered(tmp_path: Path) -> None:
    class FakeModel:
        def __init__(self, segments: list[Any]) -> None:
            self._segments = segments

        def transcribe(self, *_args: Any, **_kwargs: Any) -> list[Any]:
            return self._segments

    service = speech.SpeechToTextService(tmp_path / "m.bin")
    clear = _speech_wave(1.0, rms=0.05)

    service._model = FakeModel([
        SimpleNamespace(text="Altyazı M.K.", probability=0.92),
        SimpleNamespace(text="Abone olmayı unutmayın", probability=0.95),
        SimpleNamespace(text="anlamsız mırıltı", probability=0.20),
        SimpleNamespace(text="Yeni görev ekle", probability=0.88),
    ])
    assert service.transcribe(clear) == "Yeni görev ekle"


class _FakeResponse(io.BytesIO):
    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()


def test_model_downloader_when_valid_should_write_atomically_and_report_progress(tmp_path: Path) -> None:
    payload = b"x" * 1024
    target = tmp_path / "models" / "ggml-test.bin"
    progress: list[int] = []
    result = model_downloader.download_whisper_model(
        url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-test.bin",
        target_path=target,
        progress_cb=progress.append,
        opener=lambda _req, timeout=30: _FakeResponse(payload),
        min_bytes=100,
    )
    assert result == target
    assert target.read_bytes() == payload
    assert not target.with_suffix(".bin.part").exists()
    assert progress and progress[-1] == 100


def test_model_downloader_when_cancelled_should_delete_partial_and_raise(tmp_path: Path) -> None:
    cancel = threading.Event()
    cancel.set()
    target = tmp_path / "ggml-test.bin"
    with pytest.raises(SpeechDownloadCancelledError):
        model_downloader.download_whisper_model(
            url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-test.bin",
            target_path=target,
            cancel_event=cancel,
            opener=lambda _req, timeout=30: _FakeResponse(b"x" * 2048),
            min_bytes=100,
        )
    assert not target.exists()
    assert not target.with_suffix(".bin.part").exists()


def test_model_downloader_when_url_invalid_should_raise_model_not_found(tmp_path: Path) -> None:
    target = tmp_path / "ggml-test.bin"
    for bad_url in (
        "http://huggingface.co/model.bin",
        "https://example.com/model.bin",
    ):
        with pytest.raises(SpeechModelNotFoundError):
            model_downloader.download_whisper_model(url=bad_url, target_path=target, min_bytes=10)


def test_model_downloader_when_file_too_small_should_delete_partial_and_raise(tmp_path: Path) -> None:
    target = tmp_path / "ggml-test.bin"
    with pytest.raises(SpeechModelNotFoundError):
        model_downloader.download_whisper_model(
            url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-test.bin",
            target_path=target,
            opener=lambda _req, timeout=30: _FakeResponse(b"not-a-model"),
            min_bytes=1024,
        )
    assert not target.exists()
    assert not target.with_suffix(".bin.part").exists()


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
