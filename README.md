<div align="center">

# Proje Yönetim ve Takip Platformu

**Fikirden teslimata, tek ve çevrimdışı masaüstü çalışma alanı.**

PySide6 + QML arayüzü, SQLAlchemy destekli yerel SQLite veritabanı ve `whisper.cpp` çevrimdışı sesli dikte motoruyla bireysel geliştiriciler ve küçük ekipler için tasarlanmış modern proje, görev ve not yönetim uygulaması.

<p>
  <a href="https://github.com/Yusufygc/Proje_Yonetim_Platformu/releases/latest">
    <img src="https://img.shields.io/badge/s%C3%BCr%C3%BCm-0.2.0-38BDF8?style=for-the-badge" alt="Sürüm 0.2.0" />
  </a>
  <a href="https://github.com/Yusufygc/Proje_Yonetim_Platformu/actions/workflows/ci.yml">
    <img src="https://github.com/Yusufygc/Proje_Yonetim_Platformu/actions/workflows/ci.yml/badge.svg" alt="CI Durumu" height="28" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/PySide6-6.6+-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6 6.6+" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0+-D71F00?style=for-the-badge" alt="SQLAlchemy 2.0+" />
  <img src="https://img.shields.io/badge/whisper.cpp-%C3%87evrimd%C4%B1%C5%9F%C4%B1%20STT-6366F1?style=for-the-badge" alt="whisper.cpp Çevrimdışı STT" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Windows" />
</p>

<p>
  <a href="#öne-çıkan-özellikler">Özellikler</a> •
  <a href="#ekran-görüntüleri">Ekran Görüntüleri</a> •
  <a href="#klavye-kısayolları">Kısayollar</a> •
  <a href="#başlarken">Başlarken</a> •
  <a href="#mimari-ve-teknoloji-yığını">Mimari</a> •
  <a href="docs/wiki/index.md">Wiki</a> •
  <a href="https://github.com/Yusufygc/Proje_Yonetim_Platformu/releases/latest"><strong>En Son Sürümü İndir →</strong></a>
</p>

<br />

<img src="resources/images/guide/dashboard.png" alt="Proje Yönetim ve Takip Platformu — Ana Panel" width="100%" />

</div>

---

## Neden Proje Yönetim ve Takip Platformu?

| 🔒 %100 Yerel & Çevrimdışı | ⚡ Akıcı Masaüstü Performansı |
|---|---|
| Tüm projeler, görevler, notlar ve sesli komutlar cihazınızda işlenir. Hesap, bulut aboneliği veya API anahtarı gerekmez. | PySide6 + QML arayüzü, tembel yükleme, ikon önbellekleme, indeksli sorgular ve arka plan iş parçacıklarıyla yüksek tepki hızı sunar. |

| 🧭 Fikirden Ürüne Tek Akış | 🛡️ Güvenli Yedekleme & Güncelleme |
|---|---|
| Ham fikirleri tek tıkla projeye dönüştürün; 8 aşamalı süreç şeridi, WBS görev ağacı, karar kayıtları ve analitikle teslimatı izleyin. | Her açılışta otomatik SQLite yedeği alınır. Kararlı exe yapısı ve SHA-256 doğrulamalı güncelleyiciyle yeni sürümlere güvenle geçilir. |

---

## Öne Çıkan Özellikler

### 📌 Proje ve Görev Yönetimi
- **Ana Panel** — Aktif proje/görev/fikir KPI kartları, hızlı işlem çubuğu, **"Şu An Üzerinde Çalıştıklarım"** kartından tek tıkla görev tamamlama, yüksek öncelikli açık görevler ve son eklenen fikirler.
- **Projeler & Süreç Şeridi** — **Bölünmüş**, **Kartlar** ve **Tablo** görünüm modları; listeyi gizleyip açan **Odak Modu**; 8 adımlı yatay süreç şeridi (`Fikir → Tamamlandı`); durum/engellendi filtreleri, canlı sayaçlar, sıralama ve kalıcı silme onay modalı.
- **Proje Detay Sekmeleri** — Özet brifing düzeni, WBS görev ağacı, karar kayıtları, notlar, kaynak bağlantıları, çıktılar ve geçmiş akışı tek yerde.
- **WBS Görev Ağacı** — Sınırsız hiyerarşi, sürükle-bırak sıralama, satır içinde açılan kontrol listesi (checklist), durum/öncelik/tür filtreleri, görev kopyalama ve çoğaltma, `Space` ile hızlı tamamlama, **5 saniyelik "Geri Al"** bildirimi ve tamamlanan alt görevleri otomatik daraltma.

### 💡 Fikir Havuzu, Notlar ve Çevrimdışı Sesli Komut
- **Fikir Havuzu** — Fikirleri öncelik ve duruma göre olgunlaştırın, onaylanan fikirleri tek tıkla resmi projeye dönüştürün.
- **Notlarım & Çizim Tuvali** — Otomatik kaydedilen Markdown not düzenleyici; serbest çizim, geometrik şekiller, resim ekleme ve kaydırılabilir tuval araç çubuğu.
- **Çevrimdışı Sesli Komut (`whisper.cpp`)** — `ggml-large-v3-turbo-q5_0` modeliyle mikrofondan Türkçe görev, fikir ve not dikte edin. Konuşurken canlı önizleme gösterilir; sessizlik algılandığında metin otomatik onaylanır. İnternet veya API anahtarı gerekmez.

### 📊 Analitik, Komut Paleti ve Kullanma Kılavuzu
- **Gelişmiş Analitik** — Dönem farkı rozetli KPI kartları, sekmeli **Akış (Açılan / Biten)** ve **Tamamlanan** grafiği, **12 haftalık aktivite ısı haritası**, tıklanabilir durum/proje filtreleme ve `Biten | Açık` öncelik dağılımı.
- **Komut Paleti & Hızlı Yakalama** — `Ctrl+K` / `Ctrl+F` ile uygulama genelinde ok tuşu destekli arama, hızlı komutlar ve sesli destekli hızlı görev/fikir ekleme paneli.
- **Uygulama İçi Kullanma Kılavuzu** — Sol kenar çubuğundan açılan, 9 bölümlü, gerçek ekran görüntülü ve büyütme (lightbox) destekli rehber.

### 🎨 Kişiselleştirme, Veri Güvenliği ve Güncelleme
- **Tema Paketleri** — Koyu ve Açık mod + 6 küratörlü renk paleti (**Slate, Indigo, Emerald, Ocean, Rose, Violet**) ve temalara özel desenli kenar çubuğu arka planları.
- **Çift Dilli Arayüz** — Türkçe ve İngilizce arasında anında geçiş; tüm metinler çeviri anahtarlarıyla yönetilir.
- **Arşiv & Dışa Aktarma** — Arşivlenen projeleri güvenle geri yükleyin veya tüm verinizi JSON olarak dışa aktarın.
- **Otomatik Yedekleme & Bildirimler** — Başlangıçta `%LOCALAPPDATA%\ProjeTakip\.backups\` altına otomatik yedekleme ve animasyonlu toast bildirimleri.
- **Güvenli Güncelleme** — Yeni sürüm kontrolü, boyut ve zorunlu SHA-256 doğrulamasıyla tek tıkla uygulama içi güncelleme.

---

## Ekran Görüntüleri

> Görüntülerdeki tüm proje, görev ve metrik verileri örnektir.

<table>
  <tr>
    <td width="50%" align="center">
      <img src="resources/images/guide/dashboard.png" alt="Ana Panel" />
      <br /><sub><b>Ana Panel</b> — KPI özetleri ve aktif görevleri tek tıkla tamamlama</sub>
    </td>
    <td width="50%" align="center">
      <img src="resources/images/guide/projects.png" alt="Projeler ve Süreç Şeridi" />
      <br /><sub><b>Projeler</b> — Görünüm modları, Odak Modu ve 8 aşamalı süreç şeridi</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="resources/images/guide/tasks.png" alt="WBS Görev Ağacı" />
      <br /><sub><b>Görevler (WBS)</b> — Hiyerarşik ağaç, filtreler ve kontrol listesi</sub>
    </td>
    <td width="50%" align="center">
      <img src="resources/images/guide/analytics.png" alt="Analitik ve Metrikler" />
      <br /><sub><b>Analitik</b> — Dönem farkları, Akış grafiği ve 12 haftalık ısı haritası</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="resources/images/guide/search_palette.png" alt="Komut Paleti ve Hızlı Arama" />
      <br /><sub><b>Komut Paleti</b> — <code>Ctrl+K</code> ile hızlı arama ve komut çalıştırma</sub>
    </td>
    <td width="50%" align="center">
      <img src="resources/images/guide/memo.png" alt="Notlarım ve Çizim Tuvali" />
      <br /><sub><b>Notlarım</b> — Markdown düzenleyici ve serbest çizim tuvali</sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>Diğer ekran görüntülerini göster (Fikir Havuzu, Ayarlar, Açık Tema)</strong></summary>

<br />

<table>
  <tr>
    <td width="50%" align="center">
      <img src="resources/images/guide/ideas.png" alt="Fikir Havuzu" />
      <br /><sub><b>Fikir Havuzu</b> — Fikir listesi, filtreleme ve projeye dönüştürme</sub>
    </td>
    <td width="50%" align="center">
      <img src="resources/images/guide/settings.png" alt="Ayarlar ve Temalar" />
      <br /><sub><b>Ayarlar</b> — Tema paketleri, yazı tipi, dil ve veri yönetimi</sub>
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/dashboard-light.png" alt="Açık Tema — Ana Panel" width="85%" />
      <br /><sub><b>Açık Tema</b> — Koyu ve açık mod arasında anında geçiş</sub>
    </td>
  </tr>
</table>

</details>

---

## Klavye Kısayolları

| Kısayol | Kapsam | İşlev |
|---|---|---|
| <kbd>Ctrl</kbd> + <kbd>K</kbd> / <kbd>Ctrl</kbd> + <kbd>F</kbd> | Genel | Komut paletini ve hızlı aramayı aç |
| <kbd>Ctrl</kbd> + <kbd>N</kbd> | Genel | Yeni proje oluşturma penceresini aç |
| <kbd>Space</kbd> | Görevler | Seçili görevin tamamlanma durumunu değiştir (5 sn Geri Al destekli) |
| <kbd>Ctrl</kbd> + <kbd>C</kbd> | Görevler | Seçili görevi panoya kopyala |
| <kbd>Esc</kbd> | Modal / Palet | Açık komut paletini, arama penceresini veya büyütülmüş görseli kapat |

---

## Başlarken

### A) Son Kullanıcı — Kurulum Dosyası (Önerilen)

1. [En son sürümden](https://github.com/Yusufygc/Proje_Yonetim_Platformu/releases/latest) `ProjeTakipPlatformu-Setup-0.2.0.exe` dosyasını indirin.
2. Kurulumu çalıştırın. Uygulama yönetici (UAC) izni gerektirmeden `%LOCALAPPDATA%\Programs\ProjeTakipPlatformu` altına kurulur.
3. Uygulama verileri ilk açılışta otomatik oluşturulur:

```text
%LOCALAPPDATA%\ProjeTakip\
├── proje_takip.db       # SQLite veritabanı
├── updates.json         # Güncelleme tercihleri (açılış denetimi, atlanan sürüm)
├── models/              # İndirilen whisper.cpp ses modeli (güncellemelerde korunur)
├── .backups/            # Otomatik veritabanı yedekleri
└── logs/app.log         # Uygulama günlüğü
```

> [!NOTE]
> Kurulum dosyası kod imzasızdır. Windows SmartScreen uyarısı görürseniz **Ek bilgi → Yine de çalıştır** seçeneğini kullanabilirsiniz. Akıllı Uygulama Denetimi (SAC) engelinde birkaç dakika sonra tekrar deneyin veya en güncel sürümü indirin.

---

### B) Geliştirici — Kaynak Koddan Çalıştırma

```powershell
# 1. Depoyu klonla
git clone https://github.com/Yusufygc/Proje_Yonetim_Platformu.git
cd Proje_Yonetim_Platformu

# 2. Sanal ortamı oluştur ve etkinleştir (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Bağımlılıkları CI ile aynı sürümlerde yükle
pip install -r requirements-dev.txt -c requirements-lock.txt

# 4. Uygulamayı başlat (veritabanı otomatik oluşturulur)
python main.py
```

<details>
<summary><strong>macOS / Linux veya CMD aktivasyon komutları</strong></summary>

- **Windows (CMD):** `.venv\Scripts\activate.bat`
- **macOS / Linux:** `python3 -m venv .venv && source .venv/bin/activate`
- Yalnızca uygulamayı çalıştırmak için `pip install -r requirements.txt` yeterlidir.

</details>

> [!TIP]
> **Sesli komut modeli otomatik indirilir:** `whisper.cpp` (`pywhispercpp`) motorunun kullandığı `ggml-large-v3-turbo-q5_0.bin` (~574 MB) modeli ilk mikrofon kullanımında `%LOCALAPPDATA%\ProjeTakip\models\` dizinine otomatik iner. İlerleme yüzdesi mikrofon ipucunda gösterilir; tekrar tıklamak indirmeyi iptal eder. Önceden indirilmiş bir model `resources/models/` altına konursa doğrudan kullanılır.

---

## Mimari ve Teknoloji Yığını

Katmanlar arası doğrudan atlamalar ve döngüsel bağımlılıklar yasaktır; tüm iletişim `EventBus` ve `DIContainer` üzerinden yönetilir.

```mermaid
flowchart TB
    subgraph UI["Sunum Katmanı (PySide6 + QML)"]
        QML["QML Görünümler · Shell · Bileşenler"]
        VM["ViewModel'ler · Liste Modelleri · Köprüler"]
        QML <--> VM
    end

    CTRL["Controller Katmanı<br/>Project · Task · Analytics · Dashboard"]
    SVC["Servis Katmanı<br/>İş Kuralları · Hiyerarşi · speech/"]
    REPO["Repository Katmanı<br/>SQLAlchemy 2.0 ORM · Alembic"]
    DB[("SQLite<br/>%LOCALAPPDATA%/ProjeTakip/")]

    EB(("EventBus"))
    DI(("DIContainer"))

    VM --> CTRL
    CTRL --> SVC
    SVC --> REPO
    REPO --> DB

    DI -. "bağımlılık enjeksiyonu" .-> CTRL
    DI -.-> SVC
    DI -.-> REPO
    EB -. "olay bildirimi" .-> VM
    EB -.-> CTRL
    SVC -.-> EB
```

| Katman / Alan | Teknoloji | Sürüm |
|---|---|---|
| Arayüz çerçevesi | PySide6 (Qt Quick / QML) | `6.6+` |
| Veritabanı & ORM | SQLAlchemy + SQLite | `2.0+` |
| Şema migrasyonu | Alembic | `1.13+` |
| Çalışma zamanı | CPython | `3.10+` |
| Çevrimdışı STT | whisper.cpp / `pywhispercpp` | `1.5+` |
| Ses yakalama | `sounddevice` | `0.4+` |
| EXE paketleme | PyInstaller + Inno Setup 6 | `6.0+` |
| Kalite & Test | `ruff` · `mypy` · `pytest` · `pytest-qt` | `0.6+` / `1.8+` / `8.0+` |

---

## Geliştirici Rehberi

<details>
<summary><strong>📁 Klasör Yapısı</strong></summary>

```text
proje_takip_platformu/
├── app/                  # config.py, di_container.py, di_registries.py
├── controllers/          # UI ile servis katmanı arasındaki köprü
├── core/                 # EventBus, yöneticiler (Tema/Dil/Font/Yedek), QThreadPool worker'ları
├── domain/               # Enum tanımları ve SQLAlchemy modelleri
├── infrastructure/       # Alembic migrasyonları ve repository katmanı
├── presentation/
│   ├── qml/              # main.qml, shell/, views/, dialogs/, components/, theme/
│   ├── viewmodels/       # QML'e açılan ViewModel, liste modeli ve köprü sınıfları
│   └── modules.py        # Kenar çubuğu modül kayıtları
├── resources/            # Fontlar, strings.{tr,en}.json, temalar, kılavuz ekran görüntüleri
├── services/             # İş mantığı katmanı (speech/ — whisper.cpp sesli komut)
├── tests/                # pytest birim, köprü, migrasyon ve performans testleri
├── docs/                 # Wiki, proje dokümanları ve ekran görüntüleri
├── packaging/            # Sabit launcher, sürüm kaynağı, onay hash'i ve Inno Setup betiği
├── tools/                # Sürüm yayınlama aracı (release.py)
├── video/                # Otomatik tanıtım videosu hattı (kurulum dosyasına girmez)
├── scripts/              # Kalite, font ve kılavuz ekran görüntüsü betikleri
├── build_exe.py          # Kararlı exe PyInstaller derleyicisi ve özet kapısı
├── build_installer.py    # Tek komutla exe + Inno kurulum + doğrulama aracı
├── build_verify.py       # EXE ve sessiz kurulum/kaldırma doğrulayıcısı
├── version.py            # Tek uygulama sürüm kaynağı
└── main.py / main_qml.py # Uygulama giriş noktası ve QML motoru kurulumu
```

</details>

<details>
<summary><strong>📦 EXE Derleme, Sürüm Yayınlama ve Tanıtım Videosu</strong></summary>

#### Kararlı EXE ve Kurulum Paketi
```powershell
python build_installer.py
```
1. Sabit `packaging/launcher.py` ve `packaging/launcher_version_info.txt` ile `--onedir --debug=noarchive` derlemesi yapar.
2. `ProjeTakipPlatformu.exe` SHA-256 özetini `packaging/launcher.sha256` kapısıyla doğrular.
3. Yerel çalıştırma denemesi yapar (`build_verify.launch_check`).
4. Inno Setup 6 (`packaging/ProjeTakipPlatformu.iss`) ile `dist\installer\ProjeTakipPlatformu-Setup-<sürüm>.exe` ve `.sha256` üretir.

#### Yeni Sürüm Yayınlama
```powershell
python tools/release.py X.Y.Z
git push origin main
git push origin vX.Y.Z
```
Etiket push edilince `.github/workflows/release.yml` kalite kapılarını koşar, kurulum dosyasını ve `.sha256` dosyasını GitHub Releases'e yükler. `--follow-tags` hafif etiketleri göndermediği için kullanılmaz.

#### Tanıtım Videosu
```powershell
.venv\Scripts\python.exe video\build.py
```
Ayrıntılar: [docs/wiki/tanitim-videosu.md](docs/wiki/tanitim-videosu.md).

</details>

<details>
<summary><strong>🧪 Kod Kalitesi, Migrasyon ve Mimari Kurallar</strong></summary>

```powershell
# Linting
ruff check .

# Tip denetimi
mypy app controllers core domain infrastructure services presentation/viewmodels --ignore-missing-imports

# Test paketi
pytest tests/ -q

# Tüm kalite kontrolleri
python scripts/quality.py

# Yeni veritabanı migrasyonu
alembic revision --autogenerate -m "aciklama"
alembic upgrade head
```

**Temel ilkeler:**
- Doğrudan SQLite sorgusu yazılmaz; tüm veri erişimi repository katmanından geçer.
- Tema renkleri QML'de `themeBridge` üzerinden alınır; sabit renk kullanılmaz.
- Kullanıcıya görünen tüm metinler `strings.tr.json` ve `strings.en.json` anahtarlarıyla yönetilir.
- Python tarafında oluşturulan her `QObject`'e `parent=` verilir; ağır işler arka plan worker'larına alınır.
- Bir dosya 400 satırı veya bir sınıf 15 public metodu aşarsa alt modüllere bölünür.
- Tüm bağlayıcı standartlar: [docs/Project_docs/RULES.md](docs/Project_docs/RULES.md).

</details>

---

## Dokümantasyon ve Wiki

| Konu | Belge |
|---|---|
| Wiki Ana Sayfası | [docs/wiki/index.md](docs/wiki/index.md) |
| Mimari Genel Bakış | [docs/wiki/mimari-genel-bakis.md](docs/wiki/mimari-genel-bakis.md) |
| Görevler Modülü (WBS) | [docs/wiki/gorevler-modulu.md](docs/wiki/gorevler-modulu.md) |
| Analitik Sayfası | [docs/wiki/analitik-sayfasi.md](docs/wiki/analitik-sayfasi.md) |
| Sesli Komut (`whisper.cpp`) | [docs/wiki/sesli-komut.md](docs/wiki/sesli-komut.md) |
| Tema Sistemi | [docs/wiki/tema-sistemi.md](docs/wiki/tema-sistemi.md) |
| Sürüm Yayınlama | [docs/wiki/surum-yayinlama.md](docs/wiki/surum-yayinlama.md) |
| Kararlı EXE ve Dağıtım | [docs/wiki/exe-dagitim-rehberi.md](docs/wiki/exe-dagitim-rehberi.md) |
| Güncelleme Sistemi | [docs/wiki/guncelleme-sistemi.md](docs/wiki/guncelleme-sistemi.md) |
| Tanıtım Videosu | [docs/wiki/tanitim-videosu.md](docs/wiki/tanitim-videosu.md) |
| Geliştirme Standartları | [docs/Project_docs/RULES.md](docs/Project_docs/RULES.md) |

---

<div align="center">

<sub>Proje Yönetim ve Takip Platformu • Windows için PySide6 & QML ile geliştirildi</sub>

</div>
