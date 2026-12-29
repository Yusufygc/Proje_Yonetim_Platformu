"""Ses ön işleme, konuşma bandı VAD, metin temizliği ve akış işçisi kalite testleri."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import numpy as np
import numpy.typing as npt

from core.workers.transcription_worker import BLOCK_SIZE, TranscriptionWorker
from services.speech.audio_processing import (
    SAMPLE_RATE,
    TARGET_SPEECH_RMS,
    block_rms,
    is_speech_block,
    prepare_audio_for_whisper,
)
from services.speech.text_cleaner import (
    clean_segments,
    collapse_repetitions,
    strip_turkish_fillers,
)


def _harmonic_speech(seconds: float, rms: float = 0.05) -> npt.NDArray[np.float32]:
    """Konuşma bandında (300/700/1200 Hz) sentetik harmonik sinyal üretir."""
    t = np.arange(int(SAMPLE_RATE * seconds), dtype=np.float32) / SAMPLE_RATE
    wave = (
        np.sin(2.0 * np.pi * 300.0 * t)
        + 0.6 * np.sin(2.0 * np.pi * 700.0 * t)
        + 0.4 * np.sin(2.0 * np.pi * 1200.0 * t)
    ).astype(np.float32)
    return np.ascontiguousarray(wave * (rms / block_rms(wave)), dtype=np.float32)


def _sine(freq_hz: float, seconds: float, rms: float) -> npt.NDArray[np.float32]:
    t = np.arange(int(SAMPLE_RATE * seconds), dtype=np.float32) / SAMPLE_RATE
    wave = np.sin(2.0 * np.pi * freq_hz * t).astype(np.float32)
    return np.ascontiguousarray(wave * (rms / block_rms(wave)), dtype=np.float32)


# ── Ses ön işleme ve VAD ────────────────────────────────────────────────────


def test_prepare_audio_when_white_noise_or_fan_hum_should_return_empty() -> None:
    rng = np.random.default_rng(7)
    white = (rng.standard_normal(SAMPLE_RATE * 2) * 0.02).astype(np.float32)
    hum_50hz = _sine(50.0, 2.0, rms=0.05)

    assert prepare_audio_for_whisper(white)[0].size == 0
    assert prepare_audio_for_whisper(hum_50hz)[0].size == 0


def test_prepare_audio_when_quiet_speech_should_normalize_near_target_without_clipping() -> None:
    quiet = _harmonic_speech(1.2, rms=0.005)

    prepared, speech_rms = prepare_audio_for_whisper(quiet)

    assert prepared.size >= int(SAMPLE_RATE * 1.0)
    assert 0.004 <= speech_rms <= 0.006
    assert abs(block_rms(prepared) - TARGET_SPEECH_RMS) < 0.015
    assert float(np.max(np.abs(prepared))) <= 0.92


def test_prepare_audio_when_long_internal_silence_should_compact_gap() -> None:
    part = _harmonic_speech(0.6, rms=0.03)
    gap = np.zeros(int(SAMPLE_RATE * 1.5), dtype=np.float32)
    combined = np.concatenate([part, gap, part])

    prepared, _ = prepare_audio_for_whisper(combined)

    assert 0 < prepared.size < int(combined.size * 0.7)


def test_prepare_audio_when_single_click_block_should_reject() -> None:
    silence = np.zeros(BLOCK_SIZE * 5, dtype=np.float32)
    click = _harmonic_speech(0.1, rms=0.05)
    audio = np.concatenate([silence, click, silence])

    assert is_speech_block(click, noise_floor_rms=0.001) is True
    assert prepare_audio_for_whisper(audio)[0].size == 0


# ── Metin temizliği ─────────────────────────────────────────────────────────


def test_strip_turkish_fillers_when_hesitations_present_should_keep_real_words() -> None:
    assert strip_turkish_fillers("Bu görevi eee ııı yarına alalım") == "Bu görevi yarına alalım"
    assert strip_turkish_fillers("hmm, ööö proje hazır") == "proje hazır"
    assert strip_turkish_fillers("eee...") == ""
    assert strip_turkish_fillers("e-posta gönder") == "e-posta gönder"


def test_collapse_repetitions_when_three_or_more_should_collapse_but_keep_reduplications() -> None:
    assert collapse_repetitions("yavaş yavaş ilerle") == "yavaş yavaş ilerle"
    assert collapse_repetitions("adım adım yapalım") == "adım adım yapalım"
    assert collapse_repetitions("tamam tamam tamam tamam") == "tamam"
    assert collapse_repetitions("bir şey değil bir şey değil bir şey değil") == "bir şey değil"
    assert collapse_repetitions("bak tamam abi tamam abi tamam abi") == "bak tamam abi"


def test_clean_segments_when_loop_or_duplicates_or_noise_tags_should_filter() -> None:
    loop_text = " ".join(["kelime"] * 120)
    assert clean_segments([SimpleNamespace(text=loop_text, probability=0.8)], rms=0.05, duration_s=4.6) == ""

    segments = [
        SimpleNamespace(text="[Müzik] Bugün planı (alkış) bitirelim", probability=0.9),
        SimpleNamespace(text="Bugün planı bitirelim", probability=0.9),
        SimpleNamespace(text="Altyazı M.K.", probability=0.95),
        SimpleNamespace(text="İzlediğiniz için teşekkür ederim.", probability=0.9),
        SimpleNamespace(text="Yeni eee görev ekle", probability=0.88),
    ]
    assert clean_segments(segments, rms=0.05, duration_s=5.0) == "Bugün planı bitirelim Yeni görev ekle"


# ── TranscriptionWorker ─────────────────────────────────────────────────────


def test_worker_when_single_speech_block_should_wait_for_onset_confirmation() -> None:
    worker = TranscriptionWorker(service=SimpleNamespace())  # type: ignore[arg-type]
    quiet = np.zeros(BLOCK_SIZE, dtype=np.float32)
    speech_chunk = _harmonic_speech(0.1, rms=0.04)

    worker._append_chunk(quiet)
    worker._append_chunk(speech_chunk)
    assert worker._has_speech is False

    worker._append_chunk(quiet)
    assert worker._has_speech is False

    worker._append_chunk(speech_chunk)
    assert worker._has_speech is False
    worker._append_chunk(speech_chunk)
    assert worker._has_speech is True
    assert worker._utterance_samples >= BLOCK_SIZE * 3


def test_worker_when_committing_or_finalizing_should_always_run_full_decode() -> None:
    calls: list[tuple[int, bool]] = []

    class FakeService:
        def transcribe(self, audio: npt.NDArray[np.float32], *, fast_preview: bool = False) -> str:
            calls.append((audio.size, fast_preview))
            return "önizleme" if fast_preview else "nihai metin"

    worker = TranscriptionWorker(service=FakeService())  # type: ignore[arg-type]
    partials: list[str] = []
    finals: list[str] = []
    worker.signals.partial.connect(partials.append)
    worker.signals.final.connect(finals.append)

    chunk = _harmonic_speech(0.1, rms=0.04)
    for _ in range(5):
        worker._append_chunk(chunk)

    worker._emit_preview(worker._utterance_samples)
    worker._commit_utterance()

    assert calls[-1][1] is False
    assert partials == ["önizleme", ""]
    assert finals == ["nihai metin"]

    calls.clear()
    finals.clear()
    worker._finalize_audio(_harmonic_speech(0.6, rms=0.04))
    assert calls == [(int(SAMPLE_RATE * 0.6), False)]
    assert finals == ["nihai metin"]


def test_worker_when_initial_audio_too_short_should_delay_first_preview() -> None:
    worker = TranscriptionWorker(service=SimpleNamespace())  # type: ignore[arg-type]

    assert worker._should_emit_preview(10.0, int(SAMPLE_RATE * 1.0)) is False
    assert worker._should_emit_preview(10.0, int(SAMPLE_RATE * 1.6)) is True

    worker._has_emitted_preview = True
    worker._last_preview_time = 10.0
    worker._last_preview_samples = int(SAMPLE_RATE * 1.6)
    assert worker._should_emit_preview(11.0, int(SAMPLE_RATE * 2.6)) is False
    assert worker._should_emit_preview(12.0, int(SAMPLE_RATE * 2.2)) is False
    assert worker._should_emit_preview(12.0, int(SAMPLE_RATE * 2.6)) is True


def test_settings_viewmodel_when_speech_model_switched_should_persist_and_update_service(
    tmp_path: Any,
) -> None:
    from PySide6.QtWidgets import QApplication

    from app import config
    from app.di_container import DIContainer
    from infrastructure.database.db_manager import DatabaseManager
    from presentation.viewmodels.settings_viewmodel import SettingsViewModel

    app = QApplication.instance() or QApplication([])
    DatabaseManager._instance = None
    DIContainer._instance = None
    DatabaseManager.instance(f"sqlite:///{tmp_path / 'speech_pref.db'}").create_all_tables()
    container = DIContainer.instance()
    container.bootstrap()

    original = container.prefs.load_speech_model()
    try:
        container.prefs.save_speech_model("accurate")
        svm = SettingsViewModel(container, parent=app)
        assert svm.speechModel == "accurate"

        svm.setSpeechModel("fast")
        assert svm.speechModel == "fast"
        assert container.prefs.load_speech_model() == "fast"
        expected_path, _, _ = config.resolve_whisper_preset("fast")
        assert container.speech_service._model_path == expected_path
    finally:
        container.prefs.save_speech_model(original)
