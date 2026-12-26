"""QML Arayüz Giriş Noktası (main_qml.py).

DI Container'ı başlatır, QML Engine'i kurar, tema/dil/navigasyon
köprülerini ve SVG ikon sağlayıcısını bağlayarak uygulamayı açar.
"""
from __future__ import annotations

import logging
import os
import sys
import weakref
from pathlib import Path
from typing import TYPE_CHECKING, cast

# Proje kökünü import yoluna ekle
sys.path.insert(0, str(Path(__file__).parent))

# --- Windows DLL Arama Yolu Düzeltmesi (Python 3.8+) ---
if getattr(sys, "frozen", False) and sys.platform == "win32":
    _base = Path(sys._MEIPASS) if hasattr(sys, "_MEIPASS") else Path(__file__).parent
    _dll_dirs = [
        _base,
        _base / "pywhispercpp",
        _base / "_sounddevice_data" / "portaudio-binaries",
    ]
    for _d in _dll_dirs:
        if _d.exists():
            os.add_dll_directory(str(_d))

from PySide6.QtQuick import QQuickWindow  # noqa: E402

from app import config  # noqa: E402
from app.di_container import DIContainer, OnboardingService  # noqa: E402
from core.logger import setup_global_exception_handler, setup_logging  # noqa: E402
from presentation.window_geometry import setup_window_geometry  # noqa: E402

if TYPE_CHECKING:
    from PySide6.QtCore import QObject
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtWidgets import QApplication

    from presentation.viewmodels.navigation_bridge import NavigationBridge
    from presentation.viewmodels.update_viewmodel import UpdateViewModel
    from presentation.viewmodels.voice_bridge import VoiceBridge

logger = logging.getLogger(__name__)


def _init_runtime() -> DIContainer:
    """Veri klasörü, loglama ve DI container'ı hazırlar; Qt nesneleri bundan sonra oluşturulur."""
    config.migrate_legacy_data_dir()
    setup_logging()
    setup_global_exception_handler()

    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "ProjeTakip.ProjeTakipPlatformu.0.1.0"
        )

    container = DIContainer.instance()
    container.bootstrap()
    OnboardingService(container).run_if_needed()
    return container


def _create_application(container: DIContainer) -> "QApplication":
    """QApplication'ı simge ve yazı tipiyle kurar."""
    from PySide6.QtGui import QFont, QIcon  # noqa: PLC0415
    from PySide6.QtQuickControls2 import QQuickStyle  # noqa: PLC0415
    from PySide6.QtWidgets import QApplication  # noqa: PLC0415

    from presentation.dimensions import FontFamily  # noqa: PLC0415

    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName(config.APP_ORGANIZATION)

    icon_path = Path(__file__).parent / "icons" / "app_icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    font_mgr = container.fonts
    font_mgr.load_all()
    saved_family = container.prefs.load_font_family()
    effective_family = saved_family if saved_family else font_mgr.ui_font
    app.setFont(QFont(effective_family, FontFamily.DEFAULT_SIZE))
    return app


def _create_shell_bridges(container: DIContainer, app: "QApplication") -> "dict[str, QObject]":
    """Tema, dil ve gezinme köprülerini oluşturur."""
    from presentation.viewmodels.i18n_bridge import I18nBridge  # noqa: PLC0415
    from presentation.viewmodels.navigation_bridge import NavigationBridge  # noqa: PLC0415
    from presentation.viewmodels.theme_bridge import ThemeBridge  # noqa: PLC0415

    return {
        "themeBridge": ThemeBridge(container.theme, container.prefs, parent=app),
        "i18nBridge": I18nBridge(container.strings, parent=app),
        "navBridge": NavigationBridge(container.prefs, container.event_bus, parent=app),
    }


def _create_project_viewmodels(container: DIContainer, app: "QApplication") -> "dict[str, QObject]":
    """Proje, proje alt öğeleri ve pano ViewModel'lerini oluşturur."""
    from presentation.viewmodels.dashboard_viewmodel import DashboardViewModel  # noqa: PLC0415
    from presentation.viewmodels.project_subitems_viewmodel import (  # noqa: PLC0415
        ProjectSubitemsViewModel,
    )
    from presentation.viewmodels.project_viewmodel import ProjectViewModel  # noqa: PLC0415

    project = ProjectViewModel(container, parent=app)
    return {
        "projectViewModel": project,
        "projectSubitemsViewModel": ProjectSubitemsViewModel(container, project, parent=app),
        "dashboardViewModel": DashboardViewModel(container.dashboard_controller, parent=app),
    }


def _create_content_viewmodels(container: DIContainer, app: "QApplication") -> "dict[str, QObject]":
    """Görev, fikir, not, analitik, arşiv ve ayar ekranlarının ViewModel'lerini oluşturur."""
    from presentation.viewmodels.analytics_viewmodel import AnalyticsViewModel  # noqa: PLC0415
    from presentation.viewmodels.archive_viewmodel import ArchiveViewModel  # noqa: PLC0415
    from presentation.viewmodels.idea_dialog_viewmodel import IdeaDialogViewModel  # noqa: PLC0415
    from presentation.viewmodels.idea_viewmodel import IdeaViewModel  # noqa: PLC0415
    from presentation.viewmodels.memo_viewmodel import MemoViewModel  # noqa: PLC0415
    from presentation.viewmodels.settings_viewmodel import SettingsViewModel  # noqa: PLC0415
    from presentation.viewmodels.task_dialog_viewmodel import TaskDialogViewModel  # noqa: PLC0415
    from presentation.viewmodels.task_viewmodel import TaskViewModel  # noqa: PLC0415

    task = TaskViewModel(container, parent=app)
    idea = IdeaViewModel(container, parent=app)
    return {
        "taskViewModel": task,
        "taskDialogViewModel": TaskDialogViewModel(container, task, parent=app),
        "ideaViewModel": idea,
        "ideaDialogViewModel": IdeaDialogViewModel(container, idea, parent=app),
        "memoViewModel": MemoViewModel(container, parent=app),
        "analyticsViewModel": AnalyticsViewModel(container, parent=app),
        "archiveViewModel": ArchiveViewModel(container, parent=app),
        "settingsViewModel": SettingsViewModel(container, parent=app),
    }


def _create_service_viewmodels(
    container: DIContainer, app: "QApplication", nav_bridge: "NavigationBridge"
) -> "dict[str, QObject]":
    """Arama, sesli komut ve güncelleme köprülerini oluşturur."""
    from presentation.viewmodels.search_viewmodel import SearchViewModel  # noqa: PLC0415
    from presentation.viewmodels.update_viewmodel import UpdateViewModel  # noqa: PLC0415
    from presentation.viewmodels.voice_bridge import VoiceBridge  # noqa: PLC0415

    return {
        "searchViewModel": SearchViewModel(container, nav_bridge, parent=app),
        "voiceBridge": VoiceBridge(container, parent=app),
        "updateViewModel": UpdateViewModel(container, parent=app),
    }


def _create_bridges(container: DIContainer, app: "QApplication") -> "dict[str, QObject]":
    """QML bağlam özelliklerinin adı → nesne sözlüğünü, bağımlılık sırasıyla oluşturur."""
    bridges = _create_shell_bridges(container, app)
    bridges.update(_create_project_viewmodels(container, app))
    bridges.update(_create_content_viewmodels(container, app))
    bridges.update(_create_service_viewmodels(container, app, cast("NavigationBridge", bridges["navBridge"])))
    return bridges


def _schedule_startup_tasks(container: DIContainer, app: "QApplication", bridges: "dict[str, QObject]") -> None:
    """Açılış sonrası işleri ve güncelleme denetimini zamanlar."""
    from PySide6.QtCore import QTimer  # noqa: PLC0415

    update_viewmodel = cast("UpdateViewModel", bridges["updateViewModel"])
    update_viewmodel.quitRequested.connect(app.quit)
    QTimer.singleShot(200, container.run_deferred_startup_tasks)
    # Açılış yavaşlamasın diye arayüz yerleştikten sonra denetlenir.
    QTimer.singleShot(3000, lambda: update_viewmodel.checkForUpdates(True))


def _load_engine(
    container: DIContainer, app: "QApplication", bridges: "dict[str, QObject]"
) -> "QQmlApplicationEngine | None":
    """QML motorunu köprülerle kurar ve ana pencereyi yükler; yüklenemezse None döner."""
    from PySide6.QtQml import QQmlApplicationEngine  # noqa: PLC0415

    from presentation.viewmodels.icon_provider import IconImageProvider  # noqa: PLC0415

    engine = QQmlApplicationEngine()
    # Motor eklenen sağlayıcıyı sahiplenip kapanışta siler; aynı nesne iki adla eklenince iki kez
    # silinip süreç çöküyordu. QML yalnızca "icons" adını kullanıyor.
    icon_provider = IconImageProvider(container.icons)
    engine.addImageProvider("icons", icon_provider)
    provider_ref = weakref.ref(icon_provider)

    def _clear_icon_cache(_theme: str) -> None:
        provider = provider_ref()
        if provider is not None:
            provider.clear_cache()

    def _disconnect_icon_cache(*_args: object) -> None:
        try:
            container.theme.theme_changed.disconnect(_clear_icon_cache)
        except RuntimeError:
            pass

    container.theme.theme_changed.connect(_clear_icon_cache)
    engine.destroyed.connect(_disconnect_icon_cache)
    for name, bridge in bridges.items():
        engine.rootContext().setContextProperty(name, bridge)

    qml_file = Path(__file__).parent / "presentation" / "qml" / "main.qml"
    engine.load(str(qml_file))
    if not engine.rootObjects():
        logger.error("QML dosyası yüklenemedi: %s", qml_file)
        return None

    root_window = engine.rootObjects()[0]
    if isinstance(root_window, QQuickWindow):
        setup_window_geometry(root_window, container.prefs, app)
    return engine


def run_qml_app() -> int:
    """QML tabanlı arayüzü başlatan ana fonksiyon."""
    from PySide6.QtCore import QThreadPool  # noqa: PLC0415

    from presentation.modules import setup_modules  # noqa: PLC0415

    container = _init_runtime()
    app = _create_application(container)
    setup_modules(container)

    # Köprülerin hepsi parent=app ile oluşturulur: Qt sahipliği Python GC'sine karşı yeterli korumadır.
    bridges = _create_bridges(container, app)
    engine = _load_engine(container, app, bridges)
    if engine is None:
        return -1

    _schedule_startup_tasks(container, app, bridges)
    voice_bridge = cast("VoiceBridge", bridges["voiceBridge"])
    app.aboutToQuit.connect(voice_bridge.shutdown)
    exit_code = app.exec()
    # Fonksiyon dönerken Python yerel nesneleri belirsiz sırayla siler; motorun QApplication'dan önce,
    # arka plan işleri bittikten sonra yıkılması kapanışı belirli hale getirir.
    voice_bridge.shutdown()
    QThreadPool.globalInstance().waitForDone(8000)
    del engine
    return exit_code


if __name__ == "__main__":
    sys.exit(run_qml_app())
