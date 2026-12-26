"""
Asenkron işlemler için Worker altyapısı.
Main Thread'i (UI Thread) kilitlememek için ağır işlemler burada çalıştırılır.
"""
import functools
import inspect
import logging
import threading
from typing import Any, Callable

from PySide6.QtCore import QCoreApplication, QObject, QRunnable, Qt, QThreadPool, Signal, Slot

logger = logging.getLogger(__name__)


def _accepts_progress_callback(fn: Callable[..., Any]) -> bool:
    """İşlevin `progress_callback` parametresi varsa True; partial/çağrılabilir nesnelerle de çalışır.

    `__code__.co_varnames` yerel değişkenleri de içerir (yanlış pozitif) ve `functools.partial`
    gibi çağrılabilirlerde hiç yoktur (AttributeError) — imza incelemesi ikisini de çözer.
    """
    try:
        parameters = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return "progress_callback" in parameters


class WorkerSignals(QObject):
    """Worker nesnesinden UI thread'e veri iletmek için kullanılan sinyaller."""
    finished = Signal()
    error = Signal(str)
    result = Signal(object)
    progress = Signal(int)
    # `finished`'dan sonra yayılır: temizlik, çağıranın tüm slotları teslim edildikten sonra çalışır.
    released = Signal()


def _release_worker(worker: "Worker") -> None:
    """Biten worker'ın referanslarını bırakır.

    Sinyal bağlantıları Worker'ı C++ tarafında tutar; Python GC bu döngüyü göremediği için
    bağlantılar elle koparılmazsa her worker bellekte kalır.
    """
    with Worker._active_lock:
        Worker._active_workers.discard(worker)
    worker.signals.released.disconnect()
    # Nesne silinince çağıranın kurduğu kalan bağlantılar da düşer.
    worker.signals.deleteLater()


def _create_signals() -> WorkerSignals:
    """Sinyal nesnesini, kuyruklu slotların mutlaka işleneceği ana thread'e bağlar."""
    signals = WorkerSignals()
    app = QCoreApplication.instance()
    if app is not None and signals.thread() is not app.thread():
        signals.moveToThread(app.thread())
    return signals


class Worker(QRunnable):
    """
    QThreadPool içinde çalıştırılacak jenerik iş parçacığı sınıfı.

    Örnek kullanım:
        worker = Worker(my_heavy_function, arg1, arg2)
        worker.signals.result.connect(self.on_success)
        worker.signals.error.connect(self.on_error)
        worker.start()
    """

    _active_workers: set["Worker"] = set()
    _active_lock = threading.Lock()

    def __init__(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = _create_signals()
        self.setAutoDelete(False)

    @Slot()
    def run(self) -> None:
        """İşlemi arka planda çalıştırır."""
        try:
            if _accepts_progress_callback(self.fn):
                self.kwargs["progress_callback"] = self.signals.progress.emit

            result = self.fn(*self.args, **self.kwargs)
        except Exception as e:
            logger.exception("Worker failed while running %s", getattr(self.fn, "__name__", self.fn))
            self.signals.error.emit(str(e))
        else:
            self.signals.result.emit(result)
        finally:
            self.signals.finished.emit()
            self.signals.released.emit()

    def start(self) -> None:
        """Worker'i başlat ve GC'ye karşı referansı koru."""
        with Worker._active_lock:
            Worker._active_workers.add(self)
        self.signals.released.connect(
            functools.partial(_release_worker, self), Qt.ConnectionType.QueuedConnection
        )
        # QRunnable nesnesini doğrudan vermek PySide'da kalıcı bir referans bırakıyor; çağrılabilir
        # verildiğinde havuz, iş bitince referansı bırakır.
        QThreadPool.globalInstance().start(self.run)
