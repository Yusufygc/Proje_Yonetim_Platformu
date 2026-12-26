"""Worker yaşam döngüsü: iş bitince Worker ve sinyal nesnesi serbest kalmalı."""
from __future__ import annotations

import gc
import logging
import weakref

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QThreadPool
from PySide6.QtWidgets import QApplication

from core.workers.worker import Worker, WorkerSignals

_WORKER_COUNT = 20


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def _drain(qapp: QApplication) -> None:
    assert QThreadPool.globalInstance().waitForDone(5000)
    for _ in range(3):
        qapp.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    gc.collect()


def _start_workers(
    results: list[object], finished: list[int]
) -> tuple[list["weakref.ref[Worker]"], list["weakref.ref[WorkerSignals]"]]:
    workers: list[weakref.ref[Worker]] = []
    signals: list[weakref.ref[WorkerSignals]] = []
    for index in range(_WORKER_COUNT):
        worker = Worker(lambda value=index: value)
        worker.signals.result.connect(results.append)
        worker.signals.finished.connect(lambda value=index: finished.append(value))
        workers.append(weakref.ref(worker))
        signals.append(weakref.ref(worker.signals))
        worker.start()
        del worker
    return workers, signals


def test_start_when_work_completes_should_release_worker_and_signals(qapp: QApplication) -> None:
    results: list[object] = []
    finished: list[int] = []

    workers, signals = _start_workers(results, finished)
    _drain(qapp)

    assert sorted(results) == list(range(_WORKER_COUNT))  # type: ignore[type-var]
    assert sorted(finished) == list(range(_WORKER_COUNT))
    assert len(Worker._active_workers) == 0
    assert sum(ref() is not None for ref in workers) == 0
    assert sum(ref() is not None for ref in signals) == 0


def test_start_when_work_fails_should_deliver_error_then_release(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    errors: list[str] = []
    # pytest'in log yakalayıcısı traceback'i (dolayısıyla worker'ı) saklar; ölçümü bozmasın.
    monkeypatch.setattr(logging.getLogger("core.workers.worker"), "disabled", True)

    def _fail() -> None:
        raise ValueError("boom")

    worker = Worker(_fail)
    worker.signals.error.connect(errors.append)
    ref = weakref.ref(worker)
    worker.start()
    del worker
    _drain(qapp)

    assert errors == ["boom"]
    assert ref() is None
