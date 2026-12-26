# Proje Yönetim ve Takip Platformu

![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-0.1.6-38BDF8)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-6.6+-41CD52?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-D71F00)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-1.13+-6BA3BE)](https://alembic.sqlalchemy.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)](https://www.microsoft.com/windows)

Masaüstü tabanlı proje, görev ve fikir yönetim uygulaması. PySide6 ile oluşturulmuş modern arayüzü, SQLAlchemy ORM destekli SQLite veritabanı ve katmanlı mimarisiyle; bireysel geliştiriciler ve küçük ekipler için tasarlanmış, kurulum gerektirmeyen bir üretkenlik aracıdır.

---

## Özellikler

- 📊 **Ana Panel** — İstatistik kartları, hızlı eylemler, devam eden görevleri tek tıkla tamamlama, yüksek öncelikli açık görevler ve son eklenen fikirler tek ekranda
- 📁 **Proje Yönetimi** — Durum takibi (Planlandı, Aktif, Beklemede, Tamamlandı…), süreç aşamaları, sağlık durumu, öncelik, karar kayıtları, notlar ve kaynak bağlantıları
- 🗂️ **WBS Görev Ağacı** — Hiyerarşik iş kırılım yapısı; sürükle-bırak ile sıralama; durum, öncelik ve türe göre filtreleme; görev istatistik çubuğu; satırda açılan checklist; sağ tık menüsü
- 💡 **Fikir Yönetimi** — Ham fikirden projeye dönüşüm akışını izleme; durum ve önceliğe göre takip
- 🔎 **Hızlı Arama, Komut Paleti ve Arşiv** — `Ctrl+K` / `Ctrl+F` ile ok tuşu destekli arama, sesli destekli hızlı görev/fikir ekleme; arşivlenen projeleri geri yükleme; tüm veriyi JSON olarak dışa aktarma
- 🎨 **Tema Desteği** — Koyu ve açık tema; 6 küratörlü renk paleti (Slate, Indigo, Emerald, Ocean, Rose, Violet), temalara özel desenli kenar çubuğu arka planları
- 🌐 **Yerelleştirme** — Türkçe ve İngilizce arayüz; tüm metinler çeviri anahtarları üzerinden yönetilir
- 🔔 **Toast Bildirimleri** — İşlem sonuçları için animasyonlu, otomatik kapanan bildirim sistemi
- 💾 **Otomatik Yedekleme** — Başlangıçta arka planda veritabanı yedeği; `%LOCALAPPDATA%\ProjeTakip\.backups\` altında saklanır
- 🎤 **Sesli Komut (Çevrimdışı)** — `whisper.cpp` (`ggml-large-v3-turbo-q5_0`) modeliyle mikrofondan görev/fikir başlığı, açıklama ve notları yüksek doğruluklu Türkçe metne dönüştürerek girme; internet/API anahtarı gerektirmez (model ilk kullanımda otomatik indirilir)
- 📝 **Notlar ve Çizim Tuvali** — Markdown destekli otomatik kaydedilen notlar, serbest çizim, geometrik şekiller, resim ekleme ve kaydırılabilir tuval araç çubuğu
- 📋 **Görev Kopyalama, Kısayollar & Akıllı Ağaç** — Panoya kopyalama ve anında çoğaltma (duplicate), `Space` ile hızlı tamamlama, 5 saniyelik "Geri Al" bildirimi, tamamlanan alt görevlerin otomatik daraltılması ve kaydırma konumu koruması
- 📈 **Gelişmiş Metrikler ve Analitik** — Dönem farkı rozetli KPI kartları, sekmeli Akış/Tamamlanan grafiği, tıklanabilir durum/proje filtreleme, `Biten | Açık` öncelik dağılımı ve ısı haritası
- 📖 **Kullanma Kılavuzu** — Sol kenar çubuğundan erişilen, gerçek ekran görüntülü (büyütme destekli), bölüm bölüm kullanım rehberi ve kısayollar

---

## Ekran Görüntüleri

Görüntülerdeki tüm veriler örnektir.

### Ana Panel

![Ana Panel — koyu tema](docs/screenshots/dashboard.png)

### Projeler

![Proje listesi ve proje detayında süreç aşamaları](docs/screenshots/projects.png)

### Görevler (WBS)

![Hiyerarşik görev ağacı, istatistik çubuğu ve filtreler](docs/screenshots/tasks.png)

### Fikir Havuzu

![Fikir listesi ve fikir detayı](docs/screenshots/ideas.png)

### Notlarım

![Markdown not düzenleyici](docs/screenshots/memo.png)

### Analitik

![KPI kartları ve zaman serisi grafikleri](docs/screenshots/analytics.png)

### Ayarlar ve Temalar

![Tema paketi, yazı tipi, dil ve veri yönetimi ayarları](docs/screenshots/settings.png)

### Açık Tema

![Ana Panel — açık tema](docs/screenshots/dashboard-light.png)

---

## Mimari

Uygulama, katı bir katmanlı mimariye sahiptir; katmanlar arası doğrudan atlamalar ve döngüsel bağımlılıklar yasaktır.

```
┌─────────────────────────────────────────────────┐
│            Sunum Katmanı  (PySide6 + QML)       │
│   QML Görünümler · ViewModel'ler · Köprüler     │
├─────────────────────────────────────────────────┤
│            Controller Katmanı                   │
│   ProjectController · TaskController · …        │
├─────────────────────────────────────────────────┤
│            Servis Katmanı                       │
│   ProjectService · TaskService · IdeaService…   │
├─────────────────────────────────────────────────┤
│            Repository Katmanı                   │
│   SQLAlchemy ORM  ·  Alembic Migrations         │
├─────────────────────────────────────────────────┤
│   SQLite  ·  %LOCALAPPDATA%\ProjeTakip\         │
└─────────────────────────────────────────────────┘
```

Bileşenler arası iletişim `EventBus` üzerinden sağlanır; bağımlılıklar `DIContainer` tarafından enjekte edilir.

---

## Teknoloji Yığını

| Bileşen | Teknoloji | Sürüm |
|---------|-----------|-------|
| Arayüz çerçevesi | PySide6 (Qt for Python) | 6.6+ |
| Veritabanı ORM | SQLAlchemy | 2.0+ |
| Şema migrasyonu | Alembic | 1.13+ |
| Veritabanı | SQLite | — |
| Python | CPython | 3.10+ |
| EXE paketleme | PyInstaller | 6.0+ |
| Sesli komut (STT) | whisper.cpp / pywhispercpp (çevrimdışı) | 1.5+ |
| Ses yakalama | sounddevice | 0.4+ |
| Linting | ruff | 0.6+ |
| Tip denetimi | mypy | 1.8+ |
| Test | pytest + pytest-qt | 8.0+ |

---

## Başlarken

### A) Kurulum Dosyası ile — Son kullanıcı (önerilen)

GitHub Releases'ten indirilen `ProjeTakipPlatformu-Setup-<sürüm>.exe` dosyasını çalıştırıp kurulumu tamamlayın (`%LOCALAPPDATA%\Programs\ProjeTakipPlatformu` altına UAC gerektirmeden kurulur).

Uygulama verileri `%LOCALAPPDATA%\ProjeTakip\` altında otomatik oluşturulur:

```
%LOCALAPPDATA%\ProjeTakip\
├── proje_takip.db       # SQLite veritabanı
├── updates.json         # Güncelleme tercihleri (açılış denetimi, atlanan sürüm)
├── .backups/            # Otomatik yedekler
└── logs/app.log         # Uygulama günlüğü
```

---

### B) Kaynak Koddan — Geliştirici

#### 1. Depoyu klonla

```bash
git clone https://github.com/Yusufygc/Proje_Yonetim_Platformu.git
cd Proje_Yonetim_Platformu
```

#### 2. Sanal ortam oluştur ve etkinleştir

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows (Komut İstemi):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

> Etkinleştirildiğinde terminal satırı başında `(.venv)` görünür.

#### 3. Bağımlılıkları yükle

```bash
pip install -r requirements-dev.txt -c requirements-lock.txt
```

Bu komut çalışma zamanı bağımlılıklarını (`requirements.txt`) ve geliştirme araçlarını (ruff, mypy, pytest)
yükler; `-c requirements-lock.txt` geçişli paketleri CI ve yayın hattıyla aynı sürümlere sabitler.
Yalnızca uygulamayı çalıştırmak için `pip install -r requirements.txt` yeterlidir.

#### 4. Sesli komut modeli (otomatik indirme)

Sesli komut özelliği [whisper.cpp](https://github.com/ggml-org/whisper.cpp) (`pywhispercpp`) motoru ve
çok dilli `ggml-large-v3-turbo-q5_0.bin` (~574 MB) modelini kullanır.

- Model ilk mikrofon kullanımında `%LOCALAPPDATA%\ProjeTakip\models\` klasörüne otomatik olarak
  indirilir (uygulama güncellemelerinde silinmez).
- Geliştirici ortamında önceden indirilmiş bir model `resources/models/` altına konursa ikincil arama
  yolu olarak doğrudan kullanılır.
- İndirme sırasında mikrofon butonunun ipucunda ilerleme yüzdesi gösterilir; tekrar tıklamak indirmeyi
  iptal eder. İnternet yoksa veya mikrofon erişilemezse bilgilendirici uyarı (toast) gösterilir, diğer
  özellikler etkilenmez.

#### 5. Uygulamayı başlat

```bash
python main.py
```

Veritabanı ilk başlatmada otomatik oluşturulur; ayrıca `alembic upgrade head` çalıştırmaya gerek yoktur.

---

## EXE Derleme ve Sürüm Yayınlama

Kurulum dosyasını ve kararlı `.exe`'yi tek komutla derlemek için:

```powershell
python build_installer.py
```

Bu komut sırasıyla:
1. PyInstaller (`--onedir --debug=noarchive`, sabit `packaging/launcher.py` ve sabit `packaging/launcher_version_info.txt` ile) `dist\ProjeTakipPlatformu\ProjeTakipPlatformu.exe` dosyasını derler.
2. Derlenen `.exe`'nin SHA-256 özetini onaylı `packaging/launcher.sha256` kapısıyla doğrular.
3. Yerelde çalıştırma denemesi yapar (`build_verify.launch_check`).
4. Inno Setup (`packaging/ProjeTakipPlatformu.iss`) ile `dist\installer\ProjeTakipPlatformu-Setup-<sürüm>.exe` ve `.sha256` dosyasını üretip sessiz kurulum/kaldırma doğrulamasından geçirir.

> **Not (Windows SmartScreen / Akıllı Uygulama Denetimi):** Kurulum dosyası imzasızdır. SmartScreen uyarısında **Ek bilgi → Yine de çalıştır** seçilebilir; Akıllı Uygulama Denetimi (SAC) engelinde dosya birkaç dakika sonra yeniden çalıştırılmalı veya güncel sürüm indirilmelidir.

### Sürüm yayınlama ve otomatik güncelleme

Kurulu uygulama açılışta GitHub Releases'te yeni sürüm arar ve güncelleme teklif eder. Sürüm çıkarmak için:

```powershell
python tools/release.py 0.2.0
git push origin main
git push origin v0.2.0
```

Etiket push edilince `.github/workflows/release.yml` kalite kapılarını koşar, kurulum dosyasını ve `.sha256` özetini yayınlar. Kurallar: `docs/Project_docs/RULES.md` §8; adımlar ve geri alma: `docs/wiki/surum-yayinlama.md`; kararlı exe tasarımı: `docs/wiki/exe-dagitim-rehberi.md`; güncelleme mekanizması: `docs/wiki/guncelleme-sistemi.md`.

---

## Tanıtım videosu

`video/` klasörü uygulamanın kullanımını gösteren tanıtım videosunu tek komutla üretir:

```powershell
.venv\Scripts\python.exe videouild.py
```

Kurulum ve ayrıntılar: [docs/wiki/tanitim-videosu.md](docs/wiki/tanitim-videosu.md).

---

## Klasör Yapısı

```
proje_takip_platformu/
├── app/
│   ├── config.py             # Uygulama sabitleri ve yol tanımları
│   ├── di_container.py       # Dependency Injection konteyneri
│   └── di_registries.py      # Repository / Service / Controller kayıt noktaları
├── controllers/              # UI ile servis katmanı arasındaki köprü
├── core/
│   ├── events/               # EventBus — bileşenler arası gevşek bağlantı
│   ├── managers/             # ThemeManager, StringManager, FontManager, BackupManager…
│   └── workers/              # QThreadPool worker'ları (Worker, TranscriptionWorker)
├── domain/
│   ├── enums/                # TaskStatus, Priority, TaskType, IdeaStatus…
│   └── models/               # SQLAlchemy model tanımları (15 model)
├── infrastructure/
│   ├── migrations/           # Alembic migrasyon scriptleri
│   └── repositories/         # Veritabanı erişim katmanı
├── presentation/
│   ├── qml/                  # QML arayüzü: main.qml, shell/, views/, dialogs/, components/, theme/
│   ├── viewmodels/           # QML'e açılan ViewModel, liste modeli ve köprü sınıfları
│   ├── utils/                # i18n (tr()) yardımcıları
│   ├── modules.py            # Kenar çubuğu modül kayıtları (ModuleRegistry)
│   └── dimensions.py         # Font ailesi sabitleri
├── resources/
│   ├── fonts/                # JetBrains Mono, Plus Jakarta Sans
│   ├── locales/              # strings.tr.json, strings.en.json
│   ├── models/               # Yerel STT modelleri için ikincil dizin (depoya dahil değil)
│   └── themes/               # Renk paleti JSON dosyaları
├── services/                 # İş mantığı katmanı (speech/ — sesli komut)
├── tests/                    # pytest test paketi
├── docs/                     # Wiki, proje dokümanları ve ekran görüntüleri
├── icons/                    # Uygulama ikonu
├── packaging/                # Sabit launcher, sürüm kaynağı, onay hash'i ve Inno Setup betiği
├── tools/                    # Sürüm yayınlama aracı (release.py)
├── video/                    # Otomatik tanıtım videosu üretimi (kurulum dosyasına girmez)
├── scripts/                  # Yardımcı scriptler (font indirme, kalite)
├── build_exe.py              # Kararlı exe PyInstaller derleyicisi ve özet kapısı
├── build_installer.py        # Tek komutla exe + kurulum + doğrulama aracı
├── build_verify.py           # EXE ve sessiz kurulum/kaldırma doğrulayıcısı
├── version.py                # Tek uygulama sürüm kaynağı
├── main.py                   # Uygulama giriş noktası (main_qml.py'yi çağırır)
├── main_qml.py               # QML motoru ve köprü nesnelerinin kurulumu
├── pyproject.toml            # Proje meta verisi ve bağımlılıklar
└── alembic.ini               # Alembic yapılandırması
```

---

## Geliştirme

### Kod kalitesi

```bash
# Linting
ruff check .

# Tip denetimi
mypy .

# Testler
pytest

# Tüm kontroller
python scripts/quality.py
```

### Yeni migrasyon oluşturma

```bash
alembic revision --autogenerate -m "açıklama"
alembic upgrade head
```

### Dil dosyaları

Çeviri anahtarları `resources/locales/strings.tr.json` ve `strings.en.json` dosyalarındadır.
Yeni arayüz metni eklenirken her iki dosyaya da ilgili anahtar eklenmelidir.

---

## Geliştirme Notları

- Doğrudan SQLite sorgusu yazılmaz; tüm veri erişimi repository katmanı üzerinden yapılır.
- Tema renkleri QML'de `themeBridge` property'leri üzerinden alınır; QML dosyalarına sabit renk yazılmaz.
- Tüm kullanıcıya görünen metinler `tr(key, varsayılan)` ile sarmalanır.
- Python tarafında oluşturulan her `QObject`'e `parent=` verilir (bellek sızıntısını önlemek için).
- Bileşenler arası iletişim `EventBus.publish()` / `EventBus.subscribe()` ile sağlanır.
- Bir dosya 400 satırı veya bir sınıf 15 public metodu aşıyorsa alt modüllere bölünmesi gerekir.
- UI thread'i bloke eden işlemler (DB sorgusu, dosya okuma) `QThread` veya `QTimer` ile asenkrona alınır.
