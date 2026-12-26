"""Kullanma Kılavuzu için izole örnek verilerle gerçek uygulama ekran görüntüleri üretir.

Gerçek kullanıcı verisine ve ayarlarına dokunmaz; tüm dosya/tercih yollarını geçici bir
dizine yönlendirir ve çıktıları `resources/images/guide/` altına kaydeder.
"""
from __future__ import annotations

import logging
import os
import shutil
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "resources" / "images" / "guide"
WINDOW_SIZE = (1280, 760)
logger = logging.getLogger("guide.capture")


def _prepare_isolation(workdir: Path) -> None:
    """`app.config` içe aktarılmadan önce tüm veri ve tercih yollarını izole eder."""
    from PySide6.QtCore import QSettings

    home = workdir / "home"
    settings = workdir / "settings"
    (home / "logs").mkdir(parents=True, exist_ok=True)
    settings.mkdir(parents=True, exist_ok=True)

    os.environ["PROJE_TAKIP_HOME"] = str(home)
    os.environ["PROJE_TAKIP_NO_UPDATE_CHECK"] = "1"
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings))

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))


def _seed_extra_project_details(container: Any, featured_title: str) -> tuple[int, int]:
    """Öne çıkan projeye karar, not ve kaynak ekleyerek detay ekranını zenginleştirir."""
    projects = container.services.project.get_all_projects()
    featured = next(p for p in projects if p.title == featured_title)
    container.services.decision.create_decision(
        featured.id,
        "Tasarım dili kararı",
        "Tüm ekranlarda koyu/açık tema uyumlu ortak bileşen seti kullanılacak.",
    )
    container.services.note.create_note(
        featured.id,
        "İlk sürüm kapsamı",
        "Ana panel, hesap özeti ve transfer doğrulaması ilk beta sürümünde yer alacak.",
    )
    container.services.resource.create_resource(
        featured.id,
        "Arayüz tasarım rehberi",
        "https://example.com/design-guide",
    )
    tasks = container.services.task.get_tasks(featured.id)
    checklist_task = next((t for t in tasks if t.title == "Hesap özeti ekranı"), None)
    return featured.id, (checklist_task.id if checklist_task is not None else 0)


def _settle(app: Any, ticks: int = 8) -> None:
    """Arka plan işlerinin bitmesini ve QML çiziminin oturmasını bekler."""
    from PySide6.QtCore import QThreadPool

    for _ in range(3):
        QThreadPool.globalInstance().waitForDone(3000)
        app.processEvents()
        time.sleep(0.05)
    for _ in range(ticks):
        app.processEvents()
        time.sleep(0.04)


def _save_shot(window: Any, app: Any, name: str) -> None:
    """Pencere görüntüsünü `resources/images/guide/<name>.png` olarak kaydeder."""
    from PySide6.QtCore import Qt

    _settle(app, ticks=10)
    image = window.grabWindow()
    if image.isNull():
        raise RuntimeError(f"Ekran görüntüsü alınamadı: {name}")
    if image.width() > 1440:
        image = image.scaledToWidth(1440, Qt.TransformationMode.SmoothTransformation)
    target = OUT_DIR / f"{name}.png"
    if not image.save(str(target), "PNG"):
        raise RuntimeError(f"Ekran görüntüsü kaydedilemedi: {target}")
    logger.info("Saved %s (%dx%d, %d bytes)", target.name, image.width(), image.height(), target.stat().st_size)


def _run_capture(workdir: Path) -> int:
    _prepare_isolation(workdir)
    sys.excepthook = sys.__excepthook__

    from PySide6.QtCore import QCoreApplication, QEvent, QRect
    from PySide6.QtQuick import QQuickWindow

    import main_qml
    from app.di_container import DIContainer
    from presentation.modules import setup_modules
    from video.capture.seed import FEATURED_PROJECT, seed_database

    container = DIContainer.instance()
    container.bootstrap()
    seed_database(container.services, container.db, date.today())
    featured_id, checklist_task_id = _seed_extra_project_details(container, FEATURED_PROJECT)
    container.prefs.theme.save_active_mode("dark")
    container.prefs.theme.save_theme("dark")
    container.prefs.theme.save_dark_slot("dark")
    container.prefs.save_language("tr")

    app = main_qml._create_application(container)
    setup_modules(container)
    bridges = main_qml._create_bridges(container, app)
    engine = main_qml._load_engine(container, app, bridges)
    if engine is None:
        return 1

    window = cast(QQuickWindow, engine.rootObjects()[0])
    window.setGeometry(QRect(40, 40, *WINDOW_SIZE))
    window.show()
    window.requestActivate()

    nav: Any = bridges["navBridge"]
    project_vm: Any = bridges["projectViewModel"]
    task_vm: Any = bridges["taskViewModel"]
    idea_vm: Any = bridges["ideaViewModel"]
    memo_vm: Any = bridges["memoViewModel"]
    analytics_vm: Any = bridges["analyticsViewModel"]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _settle(app, ticks=16)
    nav.setSidebarCollapsed(False)
    _save_shot(window, app, "dashboard")

    project_vm.selectProject(featured_id)
    nav.navigateTo("projects")
    _save_shot(window, app, "projects")

    task_vm.selectProject(featured_id)
    nav.navigateTo("tasks")
    _settle(app, ticks=10)
    if checklist_task_id > 0:
        task_vm.selectTask(checklist_task_id)
        task_vm.taskModel.toggleChecklistExpanded(checklist_task_id)
    _save_shot(window, app, "tasks")

    nav.navigateTo("ideas")
    _settle(app, ticks=10)
    ideas = container.services.idea.get_all_ideas()
    if ideas:
        idea_vm.selectIdea(ideas[0].id)
    _save_shot(window, app, "ideas")

    nav.navigateTo("memo")
    _settle(app, ticks=10)
    memos = container.services.memo.get_all()
    if memos:
        memo_vm.selectMemo(memos[0].id)
    _save_shot(window, app, "memo")

    analytics_vm.setPeriod("weekly")
    analytics_vm.setProjectId(0)
    nav.navigateTo("analytics")
    _save_shot(window, app, "analytics")

    nav.openSearch()
    _save_shot(window, app, "search_palette")
    nav.closeSearch()

    nav.navigateTo("settings")
    _save_shot(window, app, "settings")

    window.close()
    del engine
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    container.db.engine.dispose()
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")
    workdir = Path(tempfile.mkdtemp(prefix="guide_capture_"))
    try:
        return _run_capture(workdir)
    finally:
        logging.shutdown()
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
