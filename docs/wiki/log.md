# Wiki Kayıt Defteri

## [2026-12-26] FEATURE+DOCS | Sesli Komut Motoru whisper.cpp (pywhispercpp) ile Değiştirildi
- **Motor değişimi:** Eski çevrimdışı konuşma motoru tamamen kaldırıldı; `pywhispercpp==1.5.3` ve çok dilli `ggml-large-v3-turbo-q5_0.bin` (~574 MB) modeline geçildi. Bağımlılıklar (`requirements.txt`, `pyproject.toml`, `requirements-lock.txt`, `uv.lock`), `build_exe.py`, `main.py` ve `main_qml.py` güncellendi (`numpy==2.2.6`, `platformdirs==4.12.4`, `pywhispercpp==1.5.3`).
- **Otomatik ve güvenli model indirici:** `services/speech/model_downloader.py` yalnızca `https://` ve izinli Hugging Face host'larından `.bin.part` dosyasına indirip boyut kontrolü sonrası `%LOCALAPPDATA%\ProjeTakip\models\` konumuna atomik taşır; iptalde `.part` dosyasını siler. Geliştirici ortamı için `resources/models/` ikincil arama yolu olarak korunur.
- **Servis, hız ve canlı akış:** `SpeechToTextService` lazy yükleme, `redirect_whispercpp_logs_to=False` (PyInstaller `--windowed` uyumu), dinamik `audio_ctx` penceresi, kısa/sessiz ses eleme (0,3 sn / RMS eşiği), parantez içi gürültü ve düşük enerjili halüsinasyon temizliği ile yeniden yazıldı. `TranscriptionWorker` 16 kHz mono `float32` sesi (azami 120 sn) kaydederken 1,4 sn aralıkla canlı `partial` önizleme üretir ve 1,8 sn duraklamada cümleyi otomatik onaylar.
- **Arayüz ve çeviriler:** `VoiceBridge` (`isProcessing`, `statusText`, `partialText`, indirme iptali, indirme toast'ı), `VoiceInputButton.qml` (`isBusy` vurgusu ve aşama bazlı tooltip), `AppTextInput.qml` ve `MemoEditor.qml` (konuşurken soluk italik canlı placeholder önizleme) güncellendi; `strings.tr.json` ve `strings.en.json` dosyalarına yeni `voice_*` anahtarları eklendi.
- **Yayın hattı ve belgeler:** `.github/workflows/release.yml` içindeki eski model indirme adımı kaldırıldı. `README.md`, [[sesli-komut]], [[index]], [[surum-yayinlama]], [[yol-haritasi]] ve `docs/Project_docs/` altındaki ilgili belgeler güncellendi. Testler `tests/test_stage_speech_theme.py` ve `tests/test_qml_bridges.py` içinde genişletildi.

## [2026-12-09] REVIEW | Metodoloji Denetimi: Hata Geri Bildirimi, Boyut Sınırları ve Bağımlılık Hijyeni
- **Kullanıcıya görünen hatalar:** Yinelenen proje başlığı artık sessizce başarısız olmuyor; `ProjectService` benzersiz slug üretir (`slug_exists`, sonek döngüsü). Controller'lar `controllers/error_handling.py::reports_errors` dekoratörüyle iş hatalarını (`WARNING`) ve altyapı hatalarını (`ERROR`, yığın izi) ayırıp `error_occurred` ile bildirir; kaydetme metotları `bool` döner. `saveProject`, `saveIdea`, `saveTask` yalnızca başarıda toast gösterir ve diyaloğu kapatır (eskiden hata + başarı toast'ı birlikte çıkıp diyalog kapanıyordu).
- **Türkçe metin:** `turkish_lower()` eklendi (`İ`/`I` doğru küçülür); `TaskService`/`forms.py` kullanıcıya görünen ve etkinlik günlüğü metinleri aksanlı yazıma döndü; `tests/test_ascii_turkish_texts.py` geri kaymayı yakalar.
- **Boyut ve karmaşıklık:** `run_qml_app`, `create_project`, `EventBus.publish`, `DIContainer.bootstrap`, `setup_logging`, `_load_model`, `run_alembic_migrations`, `compute_relative_move`, `StageService`/`IdeaService` uzun metotları bölündü; rol tabloları (dispatch) if zincirlerinin yerini aldı; tema tercihleri `ThemePreferences` sınıfına taşındı (`prefs.theme.*`). Slot yüzeyi büyük ViewModel'ler (`TaskViewModel`, `ProjectViewModel`, `ProjectSubitemsViewModel`) QML sözleşmesini değiştireceği için bilinçli olarak ertelendi.
- **Güvenlik:** `core/resource_target.py` kaynak adresini sınıflandırır; `openUrlOrPath` yalnızca http(s) adreslerini ve çalıştırılabilir olmayan mevcut yerel yolları açar (`tests/test_resource_target.py`).
- **Bağımlılık hijyeni:** `requirements.txt` yalnızca çalışma zamanı; geliştirme araçları `requirements-dev.txt` ve `[dependency-groups]` altında; sürümün tek kaynağı `version.py` (`pyproject.toml` `dynamic = ["version"]`); CI artık `-c requirements-lock.txt` ile yayın hattıyla aynı sürümleri kurar.
- **Diğer:** `Worker` artık `inspect.signature` ile `progress_callback` arar (`functools.partial` ve yerel değişken yanlış pozitifleri giderildi); aşama bazlı ilerleme kuralı `stage_completion_percent` içinde tekleşti; `VoiceInputButton`/`ProjectFilter` sabit renkleri tema belirteçlerine bağlandı.
- Test kapsamı genişletildi: `tests/test_save_feedback.py`, `tests/test_stage_speech_theme.py`, `tests/test_resource_target.py`.

## [2026-11-26] UPDATE | Tanıtım videosu hattı eklendi
`video/` altında kare yakalama (PySide6), Supertonic seslendirme ve Remotion kurgusu kuruldu; `pyproject.toml` içine `demo` bağımlılık grubu eklendi. Uygulama kodu değişmedi. Detay: [[tanitim-videosu]].

## [2026-11-25] FIX | SQLite `foreign_keys` Her Bağlantıda Açık
- Ayar yalnızca tek bağlantıya uygulanıyordu; artık `connect` olayında havuzdaki her bağlantıda açılıyor.
- Denetlenen yollar: Alembic ayrı motor kullandığı için tablo yeniden kurma adımları etkilenmiyor; eski yetim referanslar güncelleme ve silmeyi engellemiyor.
- `tests/test_foreign_keys.py` eklendi; [[veritabani-katmani]] ve [[yol-haritasi]] güncellendi.

## [2026-11-25] FEATURE+DOCS | Görev Ağacında Sürükle-Bırak ve Satır İçi Checklist
- Görevler sürüklenerek hedefin önüne, arkasına veya altına taşınıyor; hedef hesabı `presentation/viewmodels/task_reorder.py` saf fonksiyonunda.
- `TaskService.move_task` yeni ve eski kardeş grubunun `order_index` değerlerini yeniden diziyor.
- Checklist satır altında açılıp işaretlenebiliyor ve silinebiliyor; düzenleme diyaloğundaki checklist değişiklikleri artık kaydediliyor.
- İstatistik çubuğu, sağ tık menüsü ve checklist bölümleri ayrı QML bileşenlerine ayrıldı.
- [[gorevler-modulu]] güncellendi; çoğaltmanın alt görevleri kopyaladığını söyleyen hatalı ifade düzeltildi.
- README ekran görüntüleri ve özellik listesi güncellendi.

## [2026-11-25] LINT | Wiki Sağlık Kontrolü
- Kırık `[[bağlantı]]`, yetim sayfa ve dizinde eksik sayfa bulunmadı.
- Kodla uyuşmayan bilgiler düzeltildi: [[di-container]] (bootstrap sırası, sayılar), [[veritabani-katmani]], [[mimari-genel-bakis]], [[event-bus]], [[l10n-string-yonetimi]], [[sesli-komut]], [[yol-haritasi]].
- Bulunan kod hatası: `PRAGMA foreign_keys=ON` yalnızca tek bağlantıya uygulanıyor ([[veritabani-katmani]]).
- README veri yolları, `CLAUDE.md`/`AGENTS.md`/`RULES.md` belge yolları ve uygulama içi Bilgilendirme metinleri düzeltildi; eski arayüzü anlatan tasarım belgelerine durum notu eklendi.
- Bu kayıt defterindeki ve tarihli denetim raporlarındaki eski dosya adları tarihsel olduğu için korundu.

## [2026-11-24] FEATURE+INFRA | Orta Boyutlu Yön Okları ve Prod Hazırlığı (Kararlı EXE, Kurulum, Yayın ve Güncelleme)
- **Orta Boyutlu Yön Okları (`resources/icons/` & QML):**
  - `chevron-down`, `chevron-up`, `chevron-right`, `chevron-left`, `arrow-right`, `corner-down-left`, `corner-down-right` SVG ikonları `stroke="currentColor"` korunarak `stroke-width="1.8"` ve `viewBox="0 0 24 24"` içinde `5.5..18.5` yayılımına getirildi.
  - `AppComboBox.qml` / `ProjectFilter.qml` (`14px`), `ProjectStagesCard.qml` (`15px`), `TaskItemDelegate.qml` / `ProjectTasksTab.qml` / `GlobalSearchModal.qml` / `UpdateDialog.qml` (`13px`) boyutlarına ayarlandı; [[ikon-yonetimi]] güncellendi.
- **Kararlı EXE ve Inno Setup Dağıtım Hattı ([[exe-dagitim-rehberi]]):**
  - Tek sürüm kaynağı `version.py` (`__version__ = "0.1.4"`, `APP_NAME = "ProjeTakipPlatformu"`, `RELEASE_REPO = "Yusufygc/Proje_Yonetim_Platformu"`) oluşturuldu ve `app/config.py` (`PROJE_TAKIP_HOME` izolasyonu ve `UPDATE_PREFERENCES_PATH`) buna bağlandı.
  - Sabit giriş betiği `packaging/launcher.py`, sabit sürüm kaynağı `packaging/launcher_version_info.txt` (`1.0.0.0`), `.gitattributes` (`eol=lf`), `requirements-build.txt` ve `requirements-lock.txt` eklendi.
  - `build_exe.py` (`--onedir --debug=noarchive`, `LAUNCHER_EPOCH = 1700000000`, Qt budaması `prune`, `packaging/launcher.sha256` özet kapısı), `build_verify.py` (`launch_check`, `installer_check` ve gerçek kurulum kaydını koruyan `save_registration`/`restore_registration`) ve `build_installer.py` ile `packaging/ProjeTakipPlatformu.iss` kuruldu.
  - Eski değişken paketleme dosyaları (`packaging/*.spec`, `packaging/version_info.txt`, `scripts/{set_version.py,build_*.ps1}`, `installer/windows.iss`) kaldırıldı.
- **Sürüm Yayınlama ve Güncelleme Sistemi ([[surum-yayinlama]], [[guncelleme-sistemi]]):**
  - `tools/release.py` ve `.github/workflows/release.yml` (`TAG` enjeksiyon koruması, `-c requirements-lock.txt`, `--check-tag`, `--verify-tag`) eklendi/güncellendi.
  - `services/update_security.py` ve `services/update_service.py`: güvenli yönlendirme handler'ı, zorunlu SHA-256 doğrulaması (asset `digest` veya `.sha256` yan dosyası), 400 MB boyut sınırı, HTTP 404 boş yayın toleransı, `%LOCALAPPDATA%\ProjeTakip\updates.json` tercihleri ve `ShellExecuteW` SAC kurtarmalı `launch_installer` eklendi.
  - `UpdateViewModel`, `UpdateController`, `UpdateDialog.qml` ve `SettingsView.qml`: `STATE_WAITING` (15 sn × 40 yeniden deneme + "Beklemeyi Bırak"), `STATE_BLOCKED` (Gezgin'de seçili gösterme + "Sürüm Sayfası"), "Bu Sürümü Atla" ve Ayarlar'da açılış denetimi seçeneği eklendi; `strings.{tr,en}.json` güncellendi.
- **Doğrulama (yerel makine):**
  - `build_installer.py` iki ayrı derlemede aynı EXE özetini üretti (`9a73770e1e28573dbad29153c884cba41b39f42b83671ab5ee1ce644226e7623`), `ProjeTakipPlatformu-Setup-0.1.4.exe` (84.2 MB) + `.sha256` oluştu, 5 sn açılış denemesi ve sessiz kurulum/kaldırma (`unins000.exe`) başarıyla geçti.
  - Gerçek GitHub Release üzerinden uçtan uca indirme/kurulum akışı henüz etiket itilmediği için birim testleriyle kapsamlı doğrulandı (`tests/test_release_packaging.py`, `tests/test_build_verify.py`, `tests/test_update.py`).

## [2026-11-24] FEATURE+FIX | Notlarım Otomatik Kayıt, WBS Proje Hafızası, Fikir Dönüşüm Senkronizasyonu ve UX İyileştirmeleri
- **Notlarım (Memo) Sadeleştirme ve Otomatik Kayıt:**
  - Akış şeması modu, hazır şema (`FlowchartTemplate.js`) ve ilgili akış şeması blokları/ikonları (`capsule`, `diamond`, `parallelogram`, `workflow`) kaldırıldı; serbest çizim ve geometrik şekil araçları korundu.
  - `MemoViewModel.autoSaveMemo` ve `MemoEditor.qml` içindeki 800 ms debounce'lu `autoSaveTimer` + not/sayfa geçişinde `flushPendingAutoSave()` ile otomatik kayıt eklendi; değişiklikler toast spam'i olmadan ve imleç/geri al yığını sıfırlanmadan kaydediliyor.
- **Fikir Dönüşümü Senkronizasyonu:**
  - `ProjectViewModel`, `TaskViewModel` ve `DashboardViewModel` artık `idea.converted` olayını dinliyor; fikir projeye dönüştürüldüğünde yeni proje projeler listesine, görevler seçicisine ve dashboard istatistiklerine anında ekleniyor.
- **Görevler (WBS) Seçili Proje Kalıcılığı ve Geçiş Düzeltmesi:**
  - `PreferenceManager` `save_last_task_project_id` / `load_last_task_project_id` metotlarıyla son seçilen WBS projesini saklıyor.
  - `TaskToolbar.qml` içinde `AppComboBox` varsayılan indeksten ilk projeyi zorla seçmek yerine `taskViewModel.selectedProjectId` ile senkronize edildi (`AppComboBox.valueSelected` yalnızca kullanıcı tıklamasında tetikleniyor).
  - `ProjectTasksTab.qml` "WBS Sayfasında Aç" düğmesi artık `taskViewModel.selectProject(projectViewModel.selectedProjectId)` çağırarak doğrudan ilgili projenin görevler sayfasını açıyor.
- **Kenar Çubuğu, İkonlar ve Klavye Kısayolları:**
  - `NavigationBridge` açılışta kenar çubuğunu (`sidebarCollapsed = False`) her zaman açık başlatıyor.
  - `chevron-down/up/left/right`, `arrow-right`, `corner-down-left/right` SVG ikonları daha ince (1.6 çizgi) ve zarif boyutlara çekildi.
  - Tüm modal diyaloglara (`ProjectDialog`, `TaskDialog`, `IdeaDialog`, `ProjectNoteDialog`, `ProjectDecisionDialog`, `ProjectResourceDialog`, `ProjectOutputDialog`, `TextEditModal`) Enter/Return ile kaydetme/ekleme desteği eklendi (`isTextArea` alanlarında Ctrl+Enter).

## [2026-10-10] FEATURE | Violet, Emerald ve Slate Tema Paketlerinde Kenar Çubuğu Desenleri
- **Kenar Çubuğu Arka Plan Görselleri:**
  - Violet paketi için mor damask gül deseni (`resources/images/violet_sidebar.jpg`),
  - Emerald paketi için zümrüt yeşili damask gül deseni (`resources/images/emerald_sidebar.jpg`),
  - Slate paketi için antrasit/gümüş barok desen (`resources/images/slate_sidebar.jpg`) kenar çubuğuna entegre edildi.
  - Kullanıcı tercihi doğrultusunda Indigo temasında arka plan deseni uygulanmayıp sade tema korundu.
- **Renk ve Kontrast Uyarlamaları:** Her paketin koyu ve açık modlarına özel şeffaf karartma katmanı (`patternOverlayColor`) ve yüksek kontrastlı açık tonlu metin renkleri (`#FAF5FF`, `#F0FDF4`, `#F8FAFC`) tanımlandı.
- **ThemeBridge & Testler:** `ThemeBridge` sınıfına `isViolet`, `isEmerald` ve `isSlate` özellikleri eklenerek `_resolve_package()` yardımcı metoduyla tip güvenliği pekiştirildi; `test_theme_bridge_pattern_and_package_properties` testi tüm paketleri kapsayacak şekilde genişletildi.

## [2026-10-10] FEATURE | Ocean Tema Paketinde Kenar Çubuğuna Arka Plan Deseni
- **Kenar Çubuğu Arka Plan Görseli:** Ocean tema paketi (`ocean_dark`, `ocean_light`) seçildiğinde kenar çubuğuna (`Sidebar.qml`) okyanus mavisi damask çiçek desenli görsel (`resources/images/ocean_sidebar.jpg`) bind edildi.
- **Şeffaflık ve Yüksek Okunabilirlik:** Ocean paletine özel derin lacivert yarı saydam karartma katmanı (`patternOverlay`), buz beyazı yüksek kontrastlı metin rengi (`#F0F9FF`) ve yarı saydam buton zeminleri uygulanarak navigasyon menüsünün okunabilirliği garanti altına alındı.
- **Genelleştirilmiş Desen Mimarisi:** `Sidebar.qml` içerisindeki görsel ve renk yönetimi `hasPatternTheme`, `patternImageSource`, `patternTextColor` ve `patternOverlayColor` reaktif özellikleriyle modüler hale getirilerek Rose ve Ocean tema desenleri tek bir dinamik mimaride birleştirildi.
- **ThemeBridge & Testler:** `ThemeBridge` sınıfına `isOcean` reaktif özelliği eklendi; `tests/test_theme_palette.py::test_theme_bridge_pattern_and_package_properties` birim testi ile doğrulandı.

## [2026-10-10] FEATURE | Rose Tema Paketinde Kenar Çubuğuna Arka Plan Deseni
- **Kenar Çubuğu Arka Plan Görseli:** Rose tema paketi (`rose_dark`, `rose_light`) aktif olduğunda kenar çubuğuna (`Sidebar.qml`) damask gül desenli görsel (`resources/images/rose_sidebar.jpg`) uygulandı.
- **Şeffaflık ve Yüksek Okunabilirlik:** Arka plan deseni üzerine temaya duyarlı yarı saydam karartma katmanı (`roseOverlay`), sayfa gezinme butonlarına (`navItem`) yarı saydam arka plan kapsülü (`Qt.rgba(0, 0, 0, 0.22)`) ve yüksek kontrastlı açık gül beyazı (`#FFF0F3`) metin rengi eklenerek sayfa listesinin görünürlüğü ve okunabilirliği korundu.
- **ThemeBridge & Reaktif Özellikler:** `ThemeBridge` sınıfına `isRose` ve `activePackage` QML bildirimli (reactive) özellikleri eklenerek temalar arası geçiş anında kenar çubuğunun dinamik ve animasyonlu tepki vermesi sağlandı.
- **L10N & Analitik Test İyileştirmeleri:** `archive_viewmodel.py` içindeki durum etiketine `# l10n: data` pragması eklenerek ratchet testi güvenceye alındı; `test_analytics_overview.py` içindeki saat dilimi bağımlılığı UTC saatiyle hizalanarak giderildi.
- **Testler:** `tests/test_theme_palette.py::test_theme_bridge_rose_properties` testi eklenerek Rose teması tespit mantığı doğrulandı.

## [2026-10-10] FIX | Arşiv Senkronizasyonu ve Görev Öncelik Rozeti Çevirisi
- **Arşiv Ekranı Senkronizasyonu:** `ArchiveViewModel` sınıfı `project_controller.project_archived` sinyalini ve EventBus üzerindeki `project.archived`, `project.restored`, `project.deleted` olaylarını dinleyecek şekilde güncellendi. `ArchiveView.qml` sayfasına `Component.onCompleted` kancası eklenerek sayfa her açıldığında arşiv listesi veritabanından taze şekilde sorgulanır hale getirildi.
- **Veritabanı ve Servis Katmanı:** `ProjectRepository.get_archived()` ve `ProjectService.get_archived_projects()` metotları eklenerek yalnızca `is_archived=True` olan projelerin doğrudan sorgulanması sağlandı. `ArchiveViewModel._STATUS_LABELS` sözlüğüne `ACTIVE`, `BLOCKED` ve `ARCHIVED` durumları eklenerek arşivdeki projelerin durum rozetlerinin Türkçe gösterilmesi sağlandı.
- **Görev Öncelik Rozeti:** `ProjectTasksTab.qml` içerisindeki görev öncelik rozetinde `CRITICAL` durumu ve bilinmeyen değerler için Türkçe karşılık (`Kritik`, varsayılan `Orta`) ve uygun renk şeması (`danger`) eklendi.
- **Testler:** `tests/test_qml_bridges.py::test_archive_viewmodel` canlı arşivleme, durum etiketi çevirisi ve geri yükleme senaryolarını doğrulayacak şekilde genişletildi.

## [2026-10-09] FIX | Uygulama Her Kapanışta Çöküyordu, Güncelleme Kurulmadı
- Belirti: v0.1.1'den v0.1.2'ye uygulama içi güncelleme indirildi (özet doğru), uygulama kapandı ama kurulum gerçekleşmedi ve uygulama yeniden açılmadı; kayıtlı sürüm 0.1.1 kaldı, tekrar denetimde aynı güncelleme çıktı.
- Windows olay günlüğünde her kapanışta `ProjeTakipPlatformu.exe` çökmesi (`0xc0000409`, `ucrtbase.dll`) vardı. Kaynaktan yeniden üretildi: `main_qml.py` aynı `IconImageProvider` nesnesini `"icons"` ve `"icon"` adlarıyla iki kez ekliyordu; motor sağlayıcıyı sahiplenip kapanışta iki kez siliyordu. QML yalnızca `"icons"` kullanıyor, ikinci kayıt kaldırıldı. Kapanışta arka plan işleri beklenip motor `QApplication`'dan önce yıkılıyor.
- Kurulumun neden yapılmadığı kesinleşmedi: en olası neden, çöken süreç Windows hata raporu sırasında açık kaldığı için sessiz kurulumun dosyaları değiştirememesi. Sessiz kurulum artık `/LOG` ile `%TEMP%\ProjeTakipUpdate\install.log` yazar.
- Eski sürümlerin (0.1.1, 0.1.2) kapanışı hâlâ çöker; bu düzeltmeyi içeren sürüme ilk geçiş kurulum dosyasıyla elle yapılmalı olabilir.
- Testler: kurulum argümanları, sağlayıcının tek kez eklenmesi.

## [2026-10-09] FIX | Üst Görev Alt Görevler Bitince Kendiliğinden Kapanmıyor
- `recalculate_hierarchy` tüm alt görevler `DONE` olunca üst görevi de `DONE` yapıp kök listenin sonuna taşıyordu. Artık üst görev yalnızca kullanıcı onay kutusunu işaretleyince (veya diyalogdan Tamamlandı seçince) kapanır; alt görevler bitince Devam Ediyor görünür.
- Biten alt görev yalnızca kendi kardeş grubunun sonuna geçer, üst görev yerinde kalır. Üst görev kapatılınca kök listenin sonuna iner.
- `TaskItemDelegate.qml` onay kutusu üst görevlerde de tıklanabilir; `TaskDialog.qml` üst görev durum listesine "Tamamlandı" eklendi. Daha önce otomatik kapanmış üst görevler kapalı kalır, istenirse onay kutusundan açılır.
- Testler: üst görevin kapanmaması, alt görev ve üst görev sıralaması, diyalogdan elle kapatma.

## [2026-10-08] FIX | Testler Gerçek Veri Klasörüne Yazıyordu
- Ayar denetiminin devamında bulundu: `DIContainer.bootstrap()` log dosyasını `%LOCALAPPDATA%\ProjeTakip\logs` altında açıyor, `test_memo_viewmodel_crud` panodaki görseli `memo_images` altına kaydediyordu. Her test çalışması kullanıcının log geçmişini DEBUG gürültüsüyle döndürüyor (3 yedek x 5 MB) ve klasöre 118 baytlık test görseli ekliyordu (103 adet birikmişti, veritabanından hiçbiri referanslı değil).
- `tests/conftest.py` artık `config.DATA_DIR`, veritabanı, log, yedek ve görsel yollarını geçici dizine yönlendiriyor; `test_data_paths_when_running_tests_should_not_point_to_real_user_data` bunu doğruluyor. Test sonrası gerçek klasörün değişmediği elle doğrulandı.
- Gerçek `.backups` yedekleri gerçek uygulama açılışlarından (testler yedeği geçici dizine alıyordu); veritabanı içeriğinde test kaydı yok.

## [2026-10-08] FIX | Dikte Metni Her Alana Yazılıyordu, Testler Gerçek Ayarları Değiştiriyordu
- **Dikte:** Mikrofonla söylenen metin hızlı ekleme alanıyla birlikte arama kutusuna da yazılıyordu: sonuç sinyalini gizli olanlar dahil her mikrofon düğmesi dinliyordu. `VoiceBridge.activeOwner` + `toggleListeningFor(owner)` eklendi; yalnızca dinlemeyi başlatan düğme metni alır. Mikrofon düğmesi artık `showVoiceInput` olmayan alanlarda hiç oluşturulmuyor (`Loader`). Testler: iki alanlı QML denemesi ve sahip kaydı.
- **Ayarlar:** `QSettings(org, app)` kurucusu `setDefaultFormat`'ı yok sayıyor; testler ve çizim betikleri tema, kenar çubuğu ve pencere tercihlerini kullanıcının gerçek kayıt defterine yazıyordu. `PreferenceManager` biçimi açıkça `QSettings.defaultFormat()` ile veriyor (üretimde varsayılan NativeFormat, yer değişmedi); `tests/conftest.py` testleri geçici ini dosyasına yönlendiriyor, doğrulayan test eklendi.
- Denetim: başka global sinyal dinleyen çoğaltılmış bileşen bulunamadı (`Connections` kullanımları tekil bileşenlerde).

## [2026-10-08] FEATURE | Hızlı Görev Ekleme Alanına Sesli Dikte
- Görev listesinin altındaki mevcut hızlı ekleme satırına mikrofon düğmesi bağlandı (`showVoiceInput`). Başarıda `quickAddTask` artık "Görev oluşturuldu" bildirimi gösteriyor.
- İlk denemede araç çubuğunun altına ikinci bir hızlı ekleme alanı eklenmişti; aynı satır zaten listenin altında olduğu için geri alındı.
- Sesli dikte gerçek mikrofon ve yerel ses modeliyle denenmedi (test yalnızca ViewModel'i kapsıyor).

## [2026-10-08] FIX | Rozet (AppBadge) Görünümü
- Açık zeminde turuncu/sarı rozet yazısı okunmuyordu: yazı rengi artık temaya göre koyulaşıyor (açık tema) veya açılıyor (koyu tema); zemin ve çerçeve saydamlığı temaya göre ayarlandı.
- Durum rozetlerine (öncelik, proje sağlığı) renkli nokta eklendi (`showDot`); proje tipi nötr, noktasız kaldı, böylece üç rozet aynı görünmüyor.
- Sağlık bilinmiyorsa ("Belirsiz") rozet kırmızı yerine nötr gri; kırmızı "Tıkandı" anlamını taşır.

## [2026-10-08] CLEANUP | Graphify Projeden Kaldırıldı
- Silindi: `.graphifyignore`, `graphify-out/` (üretilmiş harita çıktıları, 2,4 MB), `.gitignore` içindeki Graphify bloğu.
- Güncellendi: `Project_docs/RULES.md` §7 (Graphify güncelleme maddesi çıkarıldı), `AGENTS.md` (graphify adımları wiki okuma/güncelleme ile değiştirildi), `Project_docs/18_PROJE_INSA_SURECI_PIPELINE.md`, `scripts/quality.py` (derleme taramasından `graphify-out` hariç tutması çıkarıldı).
- Dokunulmadı: tarihî raporlar (`SENIOR_ANALIZ_RAPORU_2026-06-12.md`, `DENETIM_RAPORU_2026-10-07.md`) ve bu günlüğün eski kayıtları; geçmişi anlatıyorlar.
- Bağımlılık, git hook veya CI adımı yoktu; başka dosya etkilenmedi.

## [2026-10-08] FEATURE | Analitik Sayfası Yeni Grafikler
- Eklendi: aktivite ısı haritası (son 12 hafta), görev durum halkası, açılan/tamamlanan akış çizgisi (net birikim), ortalama tamamlanma süresi kartı. Ayrıntı: `analitik-sayfasi`.
- "Zamanında %" kartı kaldırıldı (bitiş tarihi alanı olmadığı için anlamsızdı); haftalık etiket `H40/26` yerine `40.Hafta`; proje filtresi dönem düğmeleriyle aynı satırda en sağa alındı.
- `AnalyticsViewModel` KPI özellikleri tek `kpis` haritasında toplandı; yeni sorgular `services/analytics_overview.py` içinde.
- Çevrimdışı çizimle denendi (yazı tipi olmadan yalnızca yerleşim görüldü); açık tema ve gerçek yazı tipiyle görünüm elle kontrol edilmeli.

## [2026-10-08] REFACTOR | Tema Düğmeleri SVG İkon
- Ayarlar'daki açık/koyu düğmeleri `sun`/`moon` SVG ikonu ve "Açık"/"Koyu" yazısıyla; daraltılmış kenar çubuğundaki tema düğmesi aynı ikonlarla. Yerelleştirme metinlerindeki `●` işareti kaldırıldı.
- Metin sembolleri de SVG'ye çevrildi: açılır liste/ağaç okları (`chevron-*`), alt görev (`corner-down-right`), Enter ipucu (`corner-down-left`), boş proje durumu (`folder`), güncelleme penceresindeki `→` (`arrow-right`). Hepsi tema property'sinden boyanıyor; QML'de emoji/sembol karakterini yasaklayan test eklendi.

## [2026-10-08] REFACTOR | Emoji Yerine SVG İkon
- Çizim araç çubukları, Notlar'daki görsel düğmesi, Çıktılar'daki ataç, arama modalı, toast bildirimleri, analitik proje filtresindeki tik ve Ayarlar'daki dışa aktarma düğmesi emoji/metin sembolü yerine SVG ikon kullanıyor (21 yeni ikon dosyası). Yerelleştirme metinlerinden 📤/✅/❌ kaldırıldı.
- Bırakılanlar: tema düğmelerindeki 🌙/☀️ (istek), açılır liste ve ağaç oklarındaki `▼`/`▶`, `↳`, `◈`, `↵` metin sembolleri.
- **Hata düzeltmesi:** DrawingCanvas bölünürken "Çizim/Akış Şeması" mod düğmeleri sinyal yerine çubuğun kendi özelliğini değiştiriyordu; mod değişimi tuvale ulaşmıyordu. `modeSelected` sinyaline bağlandı, düğmeye tıklayan test eklendi. Pikselli karşılaştırma bu etkileşimi kapsamadığı için kaçmıştı.

## [2026-10-08] FIX | Koyu Tema Renk Hataları
- **Sarı satır:** Palet alfa değerleri CSS sırasıyla (`#RRGGBBAA`), Qt ise `#AARRGGBB` okuyor; `hover_overlay` (`#FFFFFF0D`) opak sarı çiziliyordu. `ThemeManager.color()` artık çıkışta çeviriyor (`*_alpha` tokenları da düzeldi).
- **Beyaz çubuk, okunmayan başlık:** `themeBridge.color("...")` slot çağrısı tema değişimini izlemiyordu; açıktan koyuya geçince bu alanlar eski renkte kalıyordu. 147 kullanım bildirimli property'ye çevrildi, tekrarını engelleyen test eklendi.
- **Kenar çubuğu:** Arama düğmesindeki emoji (yerelleştirme metninden) kaldırıldı; daralırken taşan yazı kısaltılıyor/kırpılıyor. Sürüm etiketi sabit `v0.1.1` yerine `appVersion`'dan okunuyor (`set_version.py` onu güncellemiyordu).
- **Arayüz:** Ayarlar'daki açık/koyu düğmeleri yalnızca emoji (ipucu metniyle); panodaki son fikirlerde emoji yerine SVG ikon.

## [2026-10-08] DOCS | Sürüm Yayınlama Süreci ve Kuralı
- `surum-yayinlama` wiki sayfası eklendi (sürüm numarası, yayın adımları, kontrol listesi, hata/geri alma tablosu, güvenlik).
- `Project_docs/RULES.md` §8 "Sürüm Yayınlama ve Güncelleme Kuralları" ve `CLAUDE.md` §11 eklendi: tek sürüm kaynağı, yalnızca etiketle yayın, yayınlanmış etiket değişmez, asistan açık istek olmadan etiket/push yapmaz.
- `kurallar-ve-sozlesmeler`, `guncelleme-sistemi`, `index` ve README güncellendi; yinelenen sürüm çıkarma anlatımı tek yere indirildi.

## [2026-10-07] FEATURE | Uygulama İçi Güncelleme
- **Akış:** Açılışta GitHub Releases denetimi, "Yeni güncelleme var" penceresi, boyut/SHA-256 doğrulamalı indirme, sessiz kurulum ve yeniden açılış. Ayrıntı: `guncelleme-sistemi`.
- **Kod:** `UpdateService`, `UpdateController`, `UpdateViewModel`, `UpdateDialog.qml`, Ayarlar'da "Güncellemeleri Denetle"; yerelleştirme anahtarları (tr/en) eklendi.
- **Yayın:** `scripts/set_version.py` (dört dosyada sürüm), `.github/workflows/release.yml` (etiketle derle ve yayınla), `installer/windows.iss` (kapatma ve sessiz kurulum sonrası yeniden açma).
- **CI:** `ruff` I001/F401/F811 bulguları giderildi (28 import bloğu); `uv.lock` `keyring` kaldırılınca yeniden üretildi.
- **İlk yayın:** `v0.1.1` GitHub Releases'te (161 MB installer, API SHA-256 özeti veriyor). İlk denemede PyInstaller spec'i eski ses motoru DLL'lerini sabit `.venv` yolunda arıyordu; yol kurulu paketten hesaplanır hale geldi. Etiket, yayın oluşmadan önce yeni commit'e taşındı.
- **Doğrulanmadı:** Gerçek güncelleme (installer'ın uygulamayı kapatıp yeniden açması) için eski sürümden yeniye geçiş denenmedi; bunun için `v0.1.1` kurulu iken `v0.1.2` yayınlanmalı.
- **Test takılması:** Çizim tuvali testi motoru silmeden bittiği için pytest kapanışta takılıyordu (CI'ı 15 dk kilitliyordu); test nesneleri açıkça siliyor, `faulthandler_timeout` ve CI zaman aşımı eklendi.

## [2026-10-07] REFACTOR | DrawingCanvas Bölündü
- **`DrawingCanvas.qml`** 1325 → 399 satır. Araç çubukları, metin düzenleme penceresi ve çizim mantığı `presentation/qml/views/memo/drawing/` altına taşındı (ayrıntı: `notlar-modulu`).
- Dışa açık API (`loadDrawingJson`, `getDrawingJson`, `undo`, `redo`, `clearCanvas`, `setBackgroundImage`) değişmedi; kullanılmayan `isEraser`, `lines`, `currentLine` takma adları kaldırıldı.
- **Doğrulama:** Bölmeden önce ve sonra 11 öğe türü, 11 canlı önizleme, şablon ve geri al/yinele sahneleri yazılım çizicisiyle piksel piksel karşılaştırıldı; özetler özdeş çıktı. Bu karşılaştırma geçici betikle yapıldı, depoya eklenmedi (font/platform farkıyla kırılgan olur). Kalıcı testler saf JS yardımcılarını kapsıyor.
- Fare ile gerçek sürükleme ve çift tıklama etkileşimi otomatik denenmedi; elle kontrol gerekir.

## [2026-10-07] REFACTOR | AnalyticsView Bölündü
- **`AnalyticsView.qml`** 640 → 274 satır. Bileşenler `presentation/qml/views/analytics/` altında: `KpiCard` (beş kopya KPI kartının yerine), `ProjectFilter` (proje açılır menüsü), `TimeSeriesChart` (zaman serisi çubuk grafiği).
- Dönem düğmeleri ve iki dağılım kartı yapıları farklı olduğundan (öncelik: renk noktası + toplam payı; proje: en büyüğe göre) ortak bileşene çevrilmedi.

## [2026-10-07] REFACTOR | IdeaViewModel Bölündü
- **`IdeaViewModel`** 250 → 151 satır, public üye 21 → 10: diyalog durumu ve kaydetme `IdeaDialogViewModel`'e (`ideaDialogViewModel` QML bağlamı) taşındı; `TaskDialogViewModel` ile aynı desen. Fikir önbelleğine `cached_idea()` ile erişilir.
- **Davranış:** Kayıttan sonraki fazladan `loadIdeas()` çağrısı kaldırıldı; liste zaten controller sinyalleri ve olay veri yoluyla yenileniyor.
- `IdeaDialog`, `IdeasView`, `IdeaDetailPanel` yeni bağlamı kullanıyor.
- Açık kalanlar: `DrawingCanvas.qml` (1325), `AnalyticsView.qml` (640).

## [2026-10-07] LINT | Ölü Kod Temizliği (Denetim Bulgusu 15) ve Arayüz Düzeltmeleri
- **Silinen modüller:** `core/workers/async_worker.py`, `domain/dtos/base_dto.py`, kökteki `quality.py` (kopya; `scripts/quality.py` kaldı), `presentation/qml/shell/TopHeader.qml`, `core/managers/secret_manager.py` + `keyring` bağımlılığı (DI kaydı, test, spec hiddenimport dahil; `uv.lock` yeniden üretilmeli: `uv lock`).
- **Silinen üyeler:** kullanılmayan controller senkron sarmalayıcıları, `load_all_tasks`/`all_tasks_loaded`, `TaskService.get_all_tasks`, `TaskRepository.get_all`, `IconManager.get_icon/Icons/try_instance`, `PreferenceManager` pencere-geometri ve son-proje metotları, `FontManager.loaded_families/mono_font`, `ThemeBridge.colors/accentHover/switchTheme`, kullanılmayan ViewModel property'leri, `config` UI sabitleri, `download_fonts.ensure_fonts`.
- **Dashboard:** `DashboardService` yedi gereksiz sorguyu (kullanılmayan sayaçlar ve listeler) artık çalıştırmıyor; sayaçlar tek `_count` yardımcısıyla hesaplanıyor.
- **Yerelleştirme:** Hiçbir yerde kullanılmayan 215 anahtar (eski Widgets arayüzü kalıntısı) iki dil dosyasından silindi; 221 anahtar kaldı, parite korunuyor.
- **Arayüz düzeltmeleri:** Geçmiş sekmesi metin taşması ve bölme sırasında kaybolan `anchors.fill` satırları; eksik `chevron-right.svg`; `StandardKey` kısayol uyarıları; büyütülen pencerede başlık çubuğunun ekran dışında kalması (`presentation/window_geometry.py`).
- **Bilinçli bırakılanlar:** `TaskViewModel.deleteChecklistItem`, `toggleChecklistItem`, `NavigationBridge.showToast`, `VoiceBridge.partialText` (özellik adayı API'ler); `resources/fonts` içindeki JetBrains Mono dosyaları (artık kullanılmıyor, indirme manifestinde duruyor).

## [2026-10-07] REFACTOR | Denetim Bulgusu 9'un Kalanı: Proje Detay Paneli ve Görev ViewModel'i Bölündü
- **`ProjectDetailPanel.qml`** 1786 → 126 satır. Bileşenler `presentation/qml/views/projects/detail/` altında: `ProjectHeader`, `ProjectStagesCard`, `ProjectTabBar`, yedi sekme (`ProjectSummaryTab`, `ProjectTasksTab`, `ProjectDecisionsTab`, `ProjectNotesTab`, `ProjectResourcesTab`, `ProjectOutputsTab`, `ProjectActivityTab`) ve dört modal (`ProjectDecisionDialog`, `ProjectNoteDialog`, `ProjectResourceDialog`, `ProjectOutputDialog`). Sekmeler `addRequested`/`editRequested` sinyalleriyle diyalogları panelden açar.
- **`TaskViewModel`** 448 → 296 satır: diyalog durumu ve kaydetme `TaskDialogViewModel`'e, panoya kopyalama metni `task_clipboard.collect_task_copy_lines` saf fonksiyonuna taşındı. QML'de `taskDialogViewModel` bağlamı eklendi.
- **`TasksView.qml`** araç çubuğu `tasks/TaskToolbar.qml` olarak ayrıldı (415 → 314 satır).
- **Paketleme:** PyInstaller spec dosyalarına `presentation/qml` veri klasörü eklendi (QML dosyaları pakete girmiyordu). Derleme denenmedi.
- Açık kalanlar: `DrawingCanvas.qml` (1325), `AnalyticsView.qml` (640), `IdeaViewModel` (30 metot).

## [2026-10-07] REVIEW+REFACTOR | Eski Qt Widgets Arayüzü ve QSS Altyapısı Kaldırıldı (Denetim Bulgusu 5)
- **Silindi:** `presentation/pages`, `widgets`, `dialogs`, `shell` (45 dosya, ~8,8 bin satır), `presentation/utils/{scroll_filter,ui_utils}.py`, `tests/test_ui_smoke.py`, `scripts/commit_all.py`, `resources/styles` (QSS), `resources/illustrations`, `resources/templates` (yalnızca eski sayfalar kullanıyordu).
- **Sadeleşti:** `main.py` yalnızca QML'i başlatır (`--legacy`/`--widgets` kolu yok); `FeaturePlugin` artık `factory` taşımaz, yalnızca navigasyon meta-verisi (`presentation/modules.py` veri tabanlı); `ThemeManager(themes_dir)` QSS üretimi, ikon token'ları ve `styles_dir` olmadan; `presentation/dimensions.py` yalnızca `FontFamily`; `config.STYLES_DIR` kalktı.
- **Dokümantasyon:** README, `tema-sistemi`, `gorevler-modulu`, `liste-siralama`, `sesli-komut`, `ikon-yonetimi`, `di-container`, `kurallar-ve-sozlesmeler`, `l10n-string-yonetimi`, `mimari-genel-bakis`, `index` güncellendi. `Project_docs/` altındaki tarihsel tasarım belgelerine dokunulmadı.
- **Bilinçli işlev kaybı:** Notlar/Fikirler/Projeler/Notlarım listelerindeki sürükle-bırak sıralama yalnızca eski arayüzdeydi; QML'de karşılığı yok. `reorder` altyapısı (kolonlar, servis/controller zinciri) korundu.

## [2026-10-07] REVIEW+FIX | Denetim Raporu Bulguları 6-10: Türkçe Arama, Kalite Kapıları, Testler, ViewModel Bölme
- **[6] Arama:** `core/text_normalization` (İ/I/ı/i katlama, LIKE joker kaçırma); SQLite bağlantısına `tr_fold` fonksiyonu; liste modelleri aynı yardımcıyı kullanıyor.
- **[7] Kalite:** mypy 87 hatadan 0'a; ruff F401/F821 açık; 20 kullanılmayan import temizlendi; `.github/workflows/ci.yml` (ruff, mypy, pytest); pre-commit mypy tüm paketlerde. `ruff.exe` bu makinede Uygulama Denetimi tarafından engelli olduğundan ruff ilk kez CI'da koşacak.
- **[7 ek] Dashboard hatası:** `DashboardViewModel` servis sözlüklerini ORM nesnesi sanıp süzüyordu; son fikirler boş, yüksek öncelikli görevler başlıksızdı. Düzeltildi.
- **[8] Test:** karar, kaynak, pano servisleri, controller hata yolları, çıktı ve not akışları (+12 test).
- **[9] ViewModel bölme:** karar, not, kaynak, çıktı ve etkinlik alt kayıtları `ProjectSubitemsViewModel`'e taşındı (QML bağlamı: `projectSubitemsViewModel`); `ProjectViewModel` 456 satırdan 289'a indi.
- **[10] Katman ve UI thread:** `ProjectViewModel` servise doğrudan gitmiyor, görevler `TaskController.load_tasks` ile arka planda; etkinlik ve ek yükleme/oluşturma `ProjectController` içinde `Worker` ile asenkron.

## [2026-10-07] REVIEW+FIX | Denetim Raporu Bulguları 1, 2, 4, 3: Yedek Bütünlüğü, Tam Dışa Aktarım, Hata Bildirimi, Üst Görev Durumu
`DENETIM_RAPORU_2026-10-07.md` bulgularından ilk dördü uygulandı:
- **[1] Yedek:** `BackupManager` artık `sqlite3.Connection.backup` kullanıyor; WAL modunda `-wal` dosyasındaki veri yedeğe giriyor (regresyon testi: `test_startup_backup_when_data_only_in_wal_should_include_it`). Ayarlar'daki "Veritabanını Yedekle" butonu ve `ExportService.backup_database`, `SettingsController.backup_database`, `SettingsViewModel.backupDatabase` kaldırıldı; otomatik açılış yedeği sürüyor.
- **[Ayarlar]** Veri Yönetimi kartındaki dosya yolu bilgi satırları (veritabanı, yedek, JSON konumu) ve `dbPath`/`getDefaultBackupPath` kaldırıldı.
- **[2] Dışa aktarım:** `ExportService.export_to_json` tüm kolonları yazıyor (`format_version: 2`): projeler (aşama, görev + checklist, karar, not, kaynak, ek, etiket, etkinlik), fikirler, proje-fikir bağları, memolar. Yeni kolonlar otomatik dışa aktarılır.
- **[4] Hata bildirimi:** `presentation/viewmodels/error_reporting.forward_errors_to_toast` ile görev, aşama, karar, not, kaynak, fikir ve memo controller hataları toast olarak gösteriliyor. Görev oluşturma başarısızsa "oluşturuldu" mesajı ve diyalog kapanışı artık yok.
- **[3] Üst görev durumu:** Alt görevi olan görevin durumu alt görevlerden türetilir; `TaskService` türetilen duruma elle geçişi `TaskValidationError` ile reddeder (yalnızca Engellendi/İptal elle verilebilir). Diyalogda üst görevler için "Otomatik / Engellendi / İptal" seçenekleri, satırda onay kutusu salt gösterge.

## [2026-10-07] FIX+FEATURE | QML Backend Uyumu: Görev Tipleri, Karar Durumları, Çıktılar, Düzenleme ve Geçmiş
Backend'de olup QML'de eksik ya da uyumsuz kalan alanlar giderildi:
- **[GÖREVLER]** Satır rozeti ve diyalog `TaskType` enum'u ile hizalandı (`GROUP`, `DOCUMENTATION`, `DESIGN`, `TEST`, `REVIEW` eklendi; enum'da olmayan `MILESTONE/EPIC/PHASE/SUBTASK` kaldırıldı). "Engellendi" durumunda `blocked_reason` alanı eklendi; öncelik ve tip filtreleri `TasksView`'a bağlandı. Hover butonları artık `HoverHandler` ile satırın tamamını izliyor.
- **[PROJE DETAY]** Karar, not ve kaynak kartlarına düzenleme eklendi (`updateDecision/updateNote/updateResource`). Karar durumları `DecisionStatus` enum'una çevrildi; eski `APPROVED/PROPOSED/REJECTED` kayıtlar gösterimde çevriliyor. Kaynak tipi `REPO` yerine `GITHUB`. Backend karar silmediği için karar kartındaki çöp kutusu "iptal et" (`x`) oldu. Yeni "Geçmiş" sekmesi `ActivityLog` kayıtlarını listeler.
- **[HATA]** Çıktılar sekmesi var olmayan `Attachment.file_name` alanını kullanıyordu; `caption` alanına geçirildi.
- **[ORTAM]** Conda kalıntıları temizlendi; çalışma ortamı proje kökündeki `.venv`. PyInstaller spec dosyalarından conda DLL listesi kaldırıldı.

## [2026-10-07] FEATURE+FIX | QML Notlar Çizim/Akış Şeması, Görevler Çoğaltma/Scroll, Header Sadeleştirme ve Analitik Listesi
QML modernizasyonu ve kullanıcı deneyimi odaklı kapsamlı özellik ve arayüz geliştirmeleri tamamlandı:
- **[NOTLAR & ÇİZİM] Zengin Çizim ve Algoritma Akış Şeması Araçları:**
  - `DrawingCanvas.qml` içine geometrik şekiller (dikdörtgen, yuvarlak dikdörtgen, daire, elips, eşkenar dörtgen/baklava, yıldız, üçgen) eklendi.
  - Algoritma/Akış Şeması blokları (Başla/Bitir terminali, İşlem kutusu, Karar/Koşul, Girdi/Çıktı paralelkenarı, Bağlayıcı çemberi ve Yön okları) eklendi.
  - Notlara ve çizim tuvaline resim ekleme desteği (`MemoViewModel.insertImage`, QML `FileDialog` ve tuval üzerine `drawImage` renderlama) entegre edildi.
  - Tuval araç çubuğu çift sıralı `Flickable` düzenine dönüştürülerek küçük pencere boyutlarında taşma ve buton ezilmeleri önlendi.
  - Metin düzenleme modalı (`textEditModal`) ekranın ortasına sabitlendi, "Tamam/İptal" butonlarının ekran dışına taşması engellendi.
- **[GÖREVLER] Kopyalama, Akıllı Daraltma ve Kaydırma Konumu:**
  - `TaskViewModel.copyTaskToClipboard` ve `duplicateTask` metodları ile Görev kartı butonları ve sağ tık menüsüne panoya kopyalama ve anında çoğaltma özellikleri eklendi.
  - `TaskListModel`: Alt görevleri bulunan ve alt görevleri dahil tamamlanmış (`DONE`) olan görev dallarının varsayılan olarak kapalı (collapsed) kalması sağlandı.
  - `TasksView.qml`: Durum değiştirme, silme ve kopyalama işlemlerinde model resetlendiğinde kullanıcının sayfa başına fırlatılmasını engelleyen `savedScrollY` kaydırma konumu koruyucusu eklendi.
- **[ERİŞİLEBİLİRLİK & METİN GİRİŞİ] AppTextInput ve Tooltipler:**
  - Tek satırlı metin alanlarında (`AppTextInput.qml`) yazı uzadığında metnin görünmez kalması sorunu `ensureVisible(cursorPosition)`, yatay fare tekerleği kaydırması ve hover tooltip ile çözüldü.
  - `TaskDialog`, `TaskItemDelegate` ve `ProjectListItem` bileşenlerindeki kırpılan uzun başlıklara `ToolTip` eklendi.
- **[ARAYÜZ TEMİZLİĞİ] Header Kaldırma & "Yeni Proje" Konsolidasyonu:**
  - `main.qml` içerisindeki gereksiz `TopHeader` bileşeni tamamen kaldırılarak sayfa kullanım alanı genişletildi.
  - `DashboardView`'e sayfa başlığı eklendi; ekranlardaki yinelenen "Yeni Proje" butonları temizlenerek sadece ana akışa bırakıldı.
- **[ANALİTİK] Proje Seçici Açılır Liste Görünümü:**
  - `AnalyticsView.qml` içindeki proje seçici açılır menüsünün Qt varsayılan stilinden kaynaklanan düşük kontrastlı yazı ve zifiri siyah hover sorunu giderildi; özel `contentItem`, `background`, seçili onay işareti (✓) ve genişletilmiş popup tasarımı uygulandı.

## [2026-07-02] PERF+FIX | Üretim öncesi denetim: lazy sayfa inşası, sessiz not hatası, Worker tutarlılığı
EXE paketlemeden önce başlangıç performansı + mimari/kod kalitesi denetimi yapıldı (3 paralel
keşif ajanı: başlangıç, mimari/kod kalitesi, algoritma/sorgu — algoritma tarafında gerçek sorun
bulunmadı, dokunulmadı). Bulunan ve düzeltilen gerçek sorunlar:
- **[EN BÜYÜK ETKİ] `MainWindow._setup_ui`** artık kayıtlı 9 sayfanın (Dashboard/Projeler/
  Fikirler/Görevler/Notlarım/Analitik/Arşiv/Bilgi/Ayarlar) TAMAMINI `window.show()`'dan önce
  inşa etmiyor — her biri kendi DB sorgusunu (`load_*`) tetikliyordu, kullanıcı aynı anda sadece
  1 sayfa görüyor. `_navigate_to` artık sayfayı yalnızca ilk ziyarette (`_build_and_register_page`)
  kuruyor, `ModuleRegistry.instance().plugins()` üzerinden `page_key` eşleşmesiyle buluyor.
- **[BLOCKER] `NoteController.error_occurred`** hiçbir yere bağlı değildi — not kaydetme/
  güncelleme/silme hatası kullanıcıya tamamen sessizce kayboluyordu. `NoteListWidget`'a
  `ideas_page.py`'deki mevcut desenle (`QMessageBox.critical`) bağlandı; regresyon testi eklendi.
- `project_list_item.py`'deki 2 `except Exception: pass` (sessiz hata yutma, CLAUDE.md ihlali)
  `logger.debug` ile görünür yapıldı.
- `alembic_runner.py::HEAD_REVISION` sabiti eskiydi (`0004`), gerçek head `0007_add_memo_sort_order`
  olarak düzeltildi (migration zinciri: 0001→...→0007).
- `note_service.py` artık plain `ValueError` yerine yeni `core/exceptions/note_exceptions.py`
  (`NoteValidationError`, `NoteNotFoundError`) fırlatıyor — Proje/Görev servisleriyle tutarlı.
- Not/Memo/Dashboard/Analitik controller'larının `load_*` metodları Worker'a taşındı
  ([[worker-altyapisi]]) — artık projenin kendi standardıyla tam tutarlı.

**Bilinçli olarak dokunulmayanlar:** `project_detail_panel.py`(441)/`settings_page.py`(433)/
`info_page.py`(413) satır sınırını hafif aşıyor, `PreferenceManager` 19 public metod (limit 15) —
çalışıyor/test edilmiş, bölünmesi gerçek fayda sağlamadan risk/süre maliyeti taşıyor, kullanıcı
kararıyla sadece not düşüldü. DEBUG log seviyesi, font/tema yükleme maliyeti, `OnboardingService`
tam tablo okuması — negligible.

## [2026-07-02] FEATURE | Yeni görev artık kardeş grubunun başına ekleniyor
`TaskService.create_task`, `order_index` belirtilmediğinde artık
`TaskRepository.first_order_index()` (yeni metod: en küçük `order_index - 1`, grup
boşsa `0`) çağırıyor — önceden `next_order_index()` (en büyük `order_index + 1`,
sona ekler) kullanılıyordu. WBS ağacında yeni görev artık en üstte görünüyor.
DONE'a geçen görevi kardeş grubunun sonuna alan `_apply_status_side_effects`
davranışı (aynı `next_order_index` metodunu kullanır) kasıtlı olarak
DEĞİŞTİRİLMEDİ — iki farklı semantik ("başa ekle" / "sona ekle") artık iki ayrı
repository metoduna ayrıldı, tek bir metodu iki amaç için paylaştırmak yerine.
`tests/test_mvp_core.py`'deki sıra testleri yeni beklenen değerlere (azalan/negatif
`order_index`) güncellendi.

## [2026-07-02] FEATURE | Rose+Violet tema paketleri, liste sıralama animasyonu, font buton grubu
`_THEME_PACKAGES`'e Rose (`#F43F5E`/`#E11D48`) ve Violet (`#8B5CF6`/`#7C3AED`)
eklendi (toplam 6 paket) — `resources/themes/{rose,violet}_{dark,light}.json`
`indigo_*` şablonunun kopyası, sadece accent+sidebar alanları farklı.
Notlar/Fikirler/Projeler/Notlarım listelerindeki sürükle-bırak sıralamaya
yumuşak geçiş eklendi: `DragReorderController._move_row` artık FLIP tekniğiyle
(`_capture_positions`/`_animate_shifted_rows`) konum değiştiren satırları
`QPropertyAnimation(b"pos")` ile 200ms'de kaydırıyor (önceden anlık zıplama
vardı). Native `QListWidget` kullanan Fikirler/Notlarım için önce `setAnimated(True)`
denendi, ama bu özellik PySide6 6.11'de `QListView`'da mevcut değilmiş
(`AttributeError`, üretimde yakalandı) — kaldırılıp yerine bırakma sonrası
taşınan satıra `fade_in_current_item()` ile opacity fade-in (0.4→1.0, 150ms)
eklendi. `DragReorderController._stop_existing_anim` içinde `shiboken6.isValid()`
kontrolü eklendi — `DeleteWhenStopped` politikasıyla doğal biten bir animasyona
tekrar `.stop()` çağrısı `RuntimeError` ile çöküyordu (üretimde yakalandı,
düzeltildi). Yeni `presentation/dimensions.py::Duration` sabiti
(`FAST/REFLOW/SLOW`) sadece yeni kodda kullanılıyor, mevcut animasyon kodu
(sidebar/toast/wbs_tree) dokunulmadı. Ayrıca: Roboto/Open Sans font kaynağı
jsDelivr `@fontsource` woff2'den google/fonts değişken (variable) TTF'lerine
çevrildi — woff2 dosyaları Qt'nin Windows DirectWrite arka ucunda yükleme
hatası veriyordu (`Failed to create DirectWrite face`, üretimde yakalandı).
Ayarlar sayfasında font "Uygula" butonu önizleme kutusuyla sıkı gruplandı
(`preview_group`, `Spacing.SM`).

## [2026-07-02] REFACTOR | Ayarlar sayfası: küratörlü tema paketleri + font boyutu kaldırma
"Ayarlar sayfasının esnekliği kullanışlı mı" tartışması sonucu tema/font sistemi
sadeleştirildi. 24 alanlı manuel `ThemeEditorDialog` + `ColorPickerButton` tamamen
silindi; `ThemeManager`'daki karşılıksız kalan CRUD metodları
(`is_builtin/list_themes/create_theme/update_theme/delete_theme/duplicate_theme/
export_theme/import_theme/get_palette_copy/preview_palette/restore_preview`)
kaldırıldı. "Hızlı Vurgu" gizli kopya mekanizması (`{isim}_vurgu_kopya` üreten
`_on_accent_quick_change`) kaldırıldı — bu, `light_vurgu_kopya`/`dark_vurgu_kopya`
karmaşasının kök nedeniydi. Yerine 4 küratörlü paket geldi: Slate/Indigo/Emerald/
Ocean × Koyu/Açık = 8 sabit builtin tema dosyası
(`resources/themes/{indigo,emerald,ocean}_{dark,light}.json`, yeni). Ölü/parçalı
dosyalar (`old_dark.json`, `old_light.json`, `yedek_light.json`,
`user/dark_vurgu_kopya.json`, `user/light_vurgu_kopya.json`) silindi;
`app/di_container.py`'deki tek seferlik `_migrate_legacy_theme_slots()` mevcut
kullanıcıların tercihlerini yeni paketlere sessizce taşıyor. Font boyutu ayarı
(fiilen ölüydü — 56+ QSS dosyasında sabit `font-size` px kuralı zaten
`QApplication.setFont()` boyutunu eziyordu) tamamen kaldırıldı; kullanıcı sadece
5 küratörlü aileden (Plus Jakarta Sans, Inter, Roboto, Open Sans, Segoe UI) seçim
yapıyor. Detay: [[tema-sistemi]].

## [2026-07-02] REFACTOR | Analitik KPI sadeleştirme ve görev tamamlanınca sıralama düzeltmesi
`AnalyticsService`'teki kullanılmayan tahmini/harcanan süre toplamları (`_time_total`,
`estimated_minutes_total`/`spent_minutes_total`) ve `analytics_page.py`'deki karşılık gelen
bant + `_fmt_minutes` yardımcı fonksiyonu kaldırıldı. `TaskService`: bir görev DONE
durumuna geçtiğinde `order_index`'i kardeş grubunun sonuna taşınıyor (WBS listesinde en
alta iner) — 2026-07-01'deki "Hızlı Görev Ekle" düzeltmesinin tamamlama akışına
genişletilmiş hali. `CLAUDE.md`'ye değişiklik sonrası `pytest` çalıştırma zorunluluğu
kural olarak eklendi.

## [2026-07-02] FIX + UX | Aşama tamamlama titremesi, rozet sadeleştirme, analitik tema senkronu
`ProjectsPage._on_stage_updated` bir aşama tamamlandığında tüm proje listesini ve detay
panelinin dört alt sekmesini (Görevler/Kararlar/Notlar/Kaynaklar) gereksiz yere yeniden
yüklüyordu — tıklamada tüm sayfa yenileniyormuş gibi titremeye yol açıyordu. Artık sadece
ilgili proje çekilip `ProjectListItem.update_project()` / `ProjectDetailPanel.refresh_header()`
ile yerinde güncelleniyor. Süreç aşamaları listesindeki ayrı durum rozeti (Tamamlandı/
Aktif/Bekliyor metni) kaldırıldı; tik ikonu + renkli nokta + glow zaten yeterli sinyal
veriyordu. Proje durum/öncelik rozetlerindeki dolgulu arka planlar kaldırıldı: durum artık
tek renkli nokta (`#status_dot`), öncelik kart çerçevesi rengiyle taşınıyor
(`card-priority`); erişilebilirlik için ikisi de tooltip'te metin olarak kalıyor. Proje
detay sekme çubuğunun seçili rengi "+ Ana Görev Ekle" ile aynı accent gradyana çekildi,
süreç aşamaları ile sekme çubuğu arasına ayraç çizgi eklendi. Analitik grafiklerinin arka
planı artık Qt'nin sabit koyu/açık temasına değil uygulamanın gerçek tema paletine bağlı
(dark modda beyaz kalma sorunu giderildi); grafik yükseklikleri ve panel boşlukları
daraltılarak sayfa scrollbar ihtiyacı azaltıldı; dönem butonlarının tanımsız `btn-toggle`
sınıfına stil eklendi. Detay: [[tema-sistemi]].

## [2026-07-02] FEATURE | Süreç aşamalarında tamamlanan aşamaya tik ikonu, aktif aşamaya glow
`StageTimelineWidget`: DONE durumundaki aşamalar artık daire yerine tik (checkmark) ikonu
gösteriyor (`IconManager.get_icon`, `try_instance()` ile headless/test ortamında güvenli
daireye düşüş); ACTIVE aşama kartına `stage_active` renginde accent glow
(`QGraphicsDropShadowEffect`) eklendi. `presentation/utils/ui_utils.apply_shadow`'a
opsiyonel `color` parametresi eklendi (varsayılan siyah gölge davranışı korunur).

## [2026-07-02] STYLE | Flat tasarım geçişi: renk paleti, rozetler, sidebar, buton/combobox durumları
Light temadaki bej/krem tonlar (`background`, `border`, `scrollbar_bg`, `sidebar_active`,
`h-sidebar_bg`) nötr gri palete çevrildi (kullanıcının aktif özel teması
`light_vurgu_kopya.json`'a da aynı düzeltme uygulandı). Kritik rozetler (Yüksek/Kritik
öncelik, Engellendi/İptal/Reddedildi durum) soluk alfa zeminden solid renk + beyaz metne
geçti. Sidebar aktif sekme sert çok duraklı gradyandan düz zemin + sol vurgu çubuğuna
geçti. `QComboBox`'a açık/kapalı/disabled/dropdown-item hover durumları, butonlara
`:pressed` durumu eklendi. Proje sekme çubuğundaki kutu modeli asimetrisi (checked/
unchecked arası border kalınlık farkı, dikey hizalama hatasına yol açıyordu) giderildi.
`section-header` tipografisi büyütüldü/koyulaştırıldı. WBS tablo başlığı font boyutu
artırıldı. Detay: [[tema-sistemi]].

## [2026-07-01] FIX | Notlarım (memo) sayfasında sürükle-sırala eksikti
Kullanıcı "Notlarım sayfasında sıralama çalışmıyor" diye bildirdi; incelemede
`MemoPage`'in hiç sıralama mekanizması olmadığı görüldü (önceki liste-sıralama
işi yalnızca Notlar/Fikirler/Projeler'i kapsamıştı). `Memo.sort_order` kolonu
eklendi (migration `007_add_memo_sort_order`, `updated_at` sırasına göre
backfill), `MemoRepository`/`MemoService`/`MemoController.reorder` zinciri ve
`MemoPage`'te `QListWidget.setDragDropMode(InternalMove)` + `model().rowsMoved`
(Fikirler ile aynı desen) eklendi. Detay: [[liste-siralama]].

## [2026-07-01] FEATURE + FIX | Liste sıralama, soluk proje kartı, hızlı ekle sıra düzeltmesi
Notlar/Fikirler/Projeler listelerinde sürükle-bırak sıralama: `Note`/`Idea` modellerine
`sort_order` kolonu (migration `006_add_list_sort_order`, backfill dahil), `Project`
zaten sahip olduğu `display_order`'ı kullanıyor. UI: manuel `QVBoxLayout` listeleri
(Notlar, Projeler) için yeniden kullanılabilir `DragReorderController`
(`presentation/widgets/drag_reorder.py`); Fikirler zaten `QListWidget` olduğundan
`InternalMove` moduyla çözüldü. Detay: [[liste-siralama]]. Ayrıca: Projeler sayfası kart
görünümü artık soluk dolgu zeminli (`project_list_item.qss`) — kartlar birbirinden
görsel olarak ayrışıyor. Bugfix: "Hızlı Görev Ekle" ile eklenen görev artık her zaman
kardeş grubunun sonuna ekleniyor (`TaskRepository.next_order_index`,
`TaskService.create_task` artık `order_index`'i hiç boş bırakmıyor); önceden hesaplanmadığı
için varsayılan `0` kalıp listenin başına/ortasına düşüyordu.

## [2026-06-30] FEATURE | Sesli komut (speech-to-text)
Çevrimdışı ses tanıma motoru ile mikrofon dikteleme: `SpeechToTextService` (lazy model yükleme) →
`TranscriptionWorker` (`QThreadPool`, [[worker-altyapisi]] deseni, sürekli döngü + `stop()`) →
`VoiceInputButton`/`attach_voice_button` (`QLineEdit` + `QTextEdit` ortak destek). Görev/fikir
başlığı, hızlı görev ekle ve tüm uzun açıklama/not alanlarına 🎤 eklendi. Güncel motor:
`whisper.cpp` (`pywhispercpp`, `ggml-large-v3-turbo-q5_0.bin`). Hata
yolları (`SpeechModelNotFoundError`, `MicrophoneUnavailableError`) toast'a bağlandı, UI
bloklanmıyor. Detay: [[sesli-komut]].

## [2026-06-13] UX | Palet geçişi sonrası kontrast ve hiyerarşi onarımı
Sidebar yeni token seti (`sidebar_text`, `sidebar_text_active`, `sidebar_hover_bg`, `sidebar_active_bg`); aktif öğe 3px sol kenar + opak metin desenine geçti (alpha blend kaldırıldı). Koyu temada `text_secondary` lavanta, `border` ayrı ton, `stage_done` success yeşili. Stat kart KPI değeri primary + büyük punto. Stage row 36px sabit (`Size.STAGE_ROW_H`). Tab stili browser-tab desenine geçti. Stage butonları StringManager'a taşındı. Detay: [[tema-sistemi]], `Project_docs/UX_TEMA_GERI_BILDIRIMI_2026-06-13.md`.

## [2026-06-13] REFACTOR | Constructor injection UI'da tamamlandı
9 widget/sayfa + `Sidebar` + `Toast` + `SettingsPage` artık `theme/icons/strings/prefs/event_bus`'ı constructor parametresinden alıyor; modules.py factory'leri DI'den besler. `DIContainer`'a `strings` ve `icons` public property'leri eklendi. Sadece `MainWindow` (kompozisyon kökü) `getattr(di) or instance()` fallback'i tutuyor. Detay: [[di-container]], [[yol-haritasi]].

## [2026-06-13] FEATURE | Dil seçici ve İngilizce çeviri
`strings.en.json` (249 anahtar) + ayarlar sayfasında dil combobox'ı + `PreferenceManager.save/load_language` + bootstrap'te kalıcı dil uygulama. Locale parite testi eklendi (anahtar + placeholder eşleşmesi). Karar: canlı retranslate yerine yeniden başlatma. Detay: [[l10n-string-yonetimi]].

## [2026-06-13] UPDATE | L10N migrasyonu TAMAMLANDI
Kalan 16 dosya (3 küçük dialog, 4 liste widget'ı, dashboard/ideas/projects/info sayfaları, search, stage_timeline, project_list_item, main_window, modules) StringManager'a taşındı. Ratchet ALLOWLIST boşaldı; `strings.tr.json` 247 anahtar. SearchDialog sinyali dilden bağımsız tip koduna geçti; idea_dialog'daki sözlük→fonksiyon dönüşümünün ideas_page'de kırdığı import onarıldı. `# l10n: log` pragma'sı eklendi. Detay: [[l10n-string-yonetimi]].

## [2026-06-12] UPDATE | L10N migrasyonu 2. dalga
`project_detail_panel`, `idea_dialog`, `task_dialog`, `settings_page` StringManager'a taşındı; dialoglar `form_utils` (make_combo_column, select_combo_data, set_field_error) kullanacak şekilde sadeleştirildi. Ratchet allowlist 21→17. Detay: [[l10n-string-yonetimi]].

## [2026-06-12] UPDATE | P3 tamamlandı
DIContainer üç registry'ye bölündü (`di_registries.py`, `__getattr__` ile geriye dönük uyum); IconManager `QSvgRenderer` + `Icons` sabitleri + `try_instance()` aldı; `commit_all.py`/`download_assets.py` `scripts/` altına taşındı. Detay: [[di-container]], [[ikon-yonetimi]], [[yol-haritasi]].

## [2026-06-12] INGEST | Wiki bilgi tabanı kuruldu
İlk 11 sayfa oluşturuldu: mimari, DI, EventBus, worker, veritabanı, tema, L10N, ikon, görevler modülü, kurallar, yol haritası. Kaynak: senior analiz raporu (`Project_docs/SENIOR_ANALIZ_RAPORU_2026-06-12.md`) + P0-P2 refactor oturumu.

## [2026-06-12] UPDATE | P2 tamamlandı
`BaseRepository[T]` ile 12 repo sadeleştirildi; StringManager'a `language_changed` sinyali eklendi; L10N ratchet testi (`tests/test_l10n_no_hardcoded.py`) yazıldı; `project_dialog` string migrasyonu yapıldı. Detay: [[veritabani-katmani]], [[l10n-string-yonetimi]].

## [2026-06-12] UPDATE | P0-P1 tamamlandı
EventBus WeakMethod'a geçirildi ([[event-bus]]); `tasks_page` pakete bölündü ([[gorevler-modulu]]); monolitik `base.qss` 8 modüle ayrıldı ([[tema-sistemi]]); tema sözleşmesi bağlantıları eklendi.

## [2026-06-12] DECISION | Graphify zorunluluğu kaldırıldı
CLAUDE.md §3 silindi (kullanıcı kararı). Mimari dokümantasyon artık bu wiki üzerinde tutuluyor.

## [2026-06-12] DECISION | Yazma işlemleri senkron kalacak
SQLite WAL'de yazmalar ms seviyesinde; Worker'a taşımanın sinyal sıralaması riski kazancı aşıyor. Detay: [[worker-altyapisi]].
