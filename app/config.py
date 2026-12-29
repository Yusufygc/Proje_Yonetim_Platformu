"""
Uygulama genelinde kullanılan sabitler, yol tanımları ve çevre değişkenleri.
"""
import logging
import os
import shutil
from pathlib import Path

from version import APP_NAME as PACKAGE_APP_NAME
from version import DISPLAY_NAME, RELEASE_REPO, __version__

logger = logging.getLogger(__name__)

# --- Uygulama Kök Dizini ---
# Bu dosya app/ altında; kök dizin bir üst seviyededir.
APP_DIR = Path(__file__).parent.parent
PROJECT_ROOT = APP_DIR.parent

# --- Uygulama Kimliği ---
APP_NAME = DISPLAY_NAME
APP_VERSION = __version__
APP_ORGANIZATION = "ProjeTakip"

# --- Güncelleme ---
# Sürümler GitHub Releases üzerinden dağıtılır; depo public olduğundan token gerekmez.
UPDATE_REPOSITORY = os.getenv("PROJE_TAKIP_UPDATE_REPO", RELEASE_REPO)
UPDATE_ASSET_NAME = os.getenv("PROJE_TAKIP_UPDATE_ASSET", f"{PACKAGE_APP_NAME}-Setup-{__version__}.exe")


def _resolve_data_dir() -> Path:
    """Kullanıcı veri dizinini çözer (%LOCALAPPDATA%\\ProjeTakip veya PROJE_TAKIP_HOME).

    Test ve derleme sonrası doğrulamalarda PROJE_TAKIP_HOME gerçek kullanıcı
    verisini izole etmek için kullanılır. Önceki sürümler ~/.proje_takip
    konumunu kullanıyordu; gerçek taşıma app/config.py::migrate_legacy_data_dir()
    tarafından tek seferlik yapılır.
    """
    env_home = os.getenv("PROJE_TAKIP_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser().resolve()
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / APP_ORGANIZATION
    return Path.home() / ".proje_takip"


# --- Veri ve Yedek Dizinleri ---
LEGACY_DATA_DIR = Path.home() / ".proje_takip"
DATA_DIR = _resolve_data_dir()
DATABASE_PATH = DATA_DIR / "proje_takip.db"
BACKUPS_DIR = DATA_DIR / ".backups"
LOGS_DIR = DATA_DIR / "logs"
MEMO_IMAGES_DIR = DATA_DIR / "memo_images"
UPDATE_PREFERENCES_PATH = DATA_DIR / "updates.json"

# --- Kaynak Dizinleri ---
RESOURCES_DIR = APP_DIR / "resources"
THEMES_DIR = RESOURCES_DIR / "themes"
FONTS_DIR = RESOURCES_DIR / "fonts"

# --- Sesli Komut Modeli (whisper.cpp / GGML) ---
# Kullanıcı veri dizininde tutulur (uygulama güncellemelerinde silinmez);
# geliştirici ortamı için resources/models/ ikincil arama yolu olarak desteklenir.
SPEECH_MODELS_DIR = DATA_DIR / "models"
LEGACY_RESOURCES_MODELS_DIR = RESOURCES_DIR / "models"
_HF_WHISPER_BASE_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main"
WHISPER_MODEL_PRESETS: dict[str, dict[str, object]] = {
    "fast": {
        "name": "small-q5_1",
        "filename": "ggml-small-q5_1.bin",
        "url": f"{_HF_WHISPER_BASE_URL}/ggml-small-q5_1.bin",
        "size_mb": 181,
    },
    "accurate": {
        "name": "large-v3-turbo-q5_0",
        "filename": "ggml-large-v3-turbo-q5_0.bin",
        "url": f"{_HF_WHISPER_BASE_URL}/ggml-large-v3-turbo-q5_0.bin",
        "size_mb": 547,
    },
}
DEFAULT_WHISPER_PRESET = "accurate"
WHISPER_MODEL_NAME = str(WHISPER_MODEL_PRESETS[DEFAULT_WHISPER_PRESET]["name"])
WHISPER_MODEL_FILENAME = str(WHISPER_MODEL_PRESETS[DEFAULT_WHISPER_PRESET]["filename"])
WHISPER_MODEL_URL = str(WHISPER_MODEL_PRESETS[DEFAULT_WHISPER_PRESET]["url"])
WHISPER_MODEL_PATH = SPEECH_MODELS_DIR / WHISPER_MODEL_FILENAME


def resolve_whisper_preset(preset: str) -> tuple[Path, str, int]:
    """Seçili ses modeli ön ayarının yerel dosya yolunu, indirme URL'sini ve boyutunu (MB) döndürür."""
    key = preset if preset in WHISPER_MODEL_PRESETS else DEFAULT_WHISPER_PRESET
    meta = WHISPER_MODEL_PRESETS[key]
    return SPEECH_MODELS_DIR / str(meta["filename"]), str(meta["url"]), int(str(meta["size_mb"]))

# --- Veritabanı ---
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
ALEMBIC_MIGRATIONS_DIR = APP_DIR / "infrastructure" / "migrations"

# --- Loglama ---
LOG_FILE = LOGS_DIR / "app.log"
LOG_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
LOG_BACKUP_COUNT = 3


def ensure_data_dirs() -> None:
    """Uygulama başlangıcında gerekli veri dizinlerini oluşturur."""
    for directory in (DATA_DIR, BACKUPS_DIR, LOGS_DIR, MEMO_IMAGES_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def migrate_legacy_data_dir() -> None:
    """Eski `~/.proje_takip` veri dizinini yeni `%LOCALAPPDATA%\\ProjeTakip` konumuna taşır.

    Tek seferlik ve veri kaybetmeden yapılır (2026-07-02, Windows'ta ana dizine
    nokta-prefiksli klasör açmak yanlış konvansiyondu — Gezgin bu klasörleri
    gizlemiyor). `main.py`'de HERHANGİ bir loglama kurulumundan önce çağrılmalı:
    log dosyası bir kez açıldığında yolu değişmez, bu yüzden taşıma daha geç
    (ör. DIContainer.bootstrap() içinde) denenirse log her zaman taşıma-öncesi
    yanlış yola yazmaya devam eder (üretimde yakalandı, düzeltildi).
    """
    legacy_dir = LEGACY_DATA_DIR
    if legacy_dir == DATA_DIR or not legacy_dir.exists():
        return
    if DATABASE_PATH.exists():
        logger.warning(
            "Eski veri dizini (%s) ve yeni veri dizini (%s) ikisi de mevcut; "
            "veri kaybını önlemek için otomatik taşıma atlandı, elle kontrol gerekir.",
            legacy_dir, DATA_DIR,
        )
        return
    DATA_DIR.parent.mkdir(parents=True, exist_ok=True)
    if DATA_DIR.exists() and not _clear_stale_target_dir(legacy_dir):
        return
    _perform_move(legacy_dir)


def _clear_stale_target_dir(legacy_dir: Path) -> bool:
    """DB'siz (yarım/bozuk) bir hedef dizini temizler; başarılıysa True döner.

    DB yok (çağıran tarafta doğrulandı) ama dizin zaten var — shutil.move
    dst'yi var olan bir dizin sanıp İÇİNE taşır (istenmeyen iç içe geçme).
    Temizlik kilitli dosya yüzünden başarısız olursa move'un sessizce yanlış
    bir sonuç üretmesindense eski konuma dönülür.
    """
    shutil.rmtree(DATA_DIR, ignore_errors=True)
    if not DATA_DIR.exists():
        return True
    logger.warning(
        "Yeni veri dizini (%s) temizlenemedi (muhtemelen kilitli dosya); "
        "bu oturumda eski konum (%s) kullanılacak.",
        DATA_DIR, legacy_dir,
    )
    _fall_back_to_legacy_dir()
    return False


def _perform_move(legacy_dir: Path) -> None:
    """Eski dizini yeni konuma taşır; başarısız olursa eski konuma güvenle döner."""
    try:
        shutil.move(str(legacy_dir), str(DATA_DIR))
    except OSError as exc:
        # Kilitli dosya (ör. hâlâ çalışan bir örnek, virüs taraması) taşımayı
        # yarıda kesebilir. Veri kaybını önlemek için bu oturumda ESKİ konuma
        # dönülür — yeni (muhtemelen yarım/bozuk) hedef asla kullanılmaz.
        logger.warning(
            "Veri dizini taşınamadı (%s); bu oturumda eski konum (%s) kullanılacak, "
            "sonraki başlatmada tekrar denenecek.",
            exc, legacy_dir,
        )
        shutil.rmtree(DATA_DIR, ignore_errors=True)
        _fall_back_to_legacy_dir()
        return
    logger.info("Veri dizini taşındı: %s -> %s", legacy_dir, DATA_DIR)


def _fall_back_to_legacy_dir() -> None:
    """Taşıma başarısız olduğunda bu oturumun eski veri konumunu kullanmasını sağlar."""
    global DATA_DIR, DATABASE_PATH, BACKUPS_DIR, LOGS_DIR, MEMO_IMAGES_DIR
    global UPDATE_PREFERENCES_PATH, DATABASE_URL, LOG_FILE, SPEECH_MODELS_DIR, WHISPER_MODEL_PATH
    DATA_DIR = LEGACY_DATA_DIR
    DATABASE_PATH = DATA_DIR / "proje_takip.db"
    BACKUPS_DIR = DATA_DIR / ".backups"
    LOGS_DIR = DATA_DIR / "logs"
    MEMO_IMAGES_DIR = DATA_DIR / "memo_images"
    UPDATE_PREFERENCES_PATH = DATA_DIR / "updates.json"
    SPEECH_MODELS_DIR = DATA_DIR / "models"
    WHISPER_MODEL_PATH = SPEECH_MODELS_DIR / WHISPER_MODEL_FILENAME
    DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
    LOG_FILE = LOGS_DIR / "app.log"
