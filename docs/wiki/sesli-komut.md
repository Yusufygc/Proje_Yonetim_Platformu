# Sesli Komut (Speech-to-Text)

QML metin alanlarına (`AppTextInput`) mikrofonla dikte. Tamamen çevrimdışı — [whisper.cpp](https://github.com/ggml-org/whisper.cpp) (`pywhispercpp`) ve `ggml-large-v3-turbo-q5_0.bin` modeliyle noktalama ve büyük/küçük harfi düzgün Türkçe metin üretir; API anahtarı gerektirmez.

## Mimari (katman sırası)

```
VoiceInputButton.qml + VoiceBridge (UI)
  → TranscriptionWorker (QThreadPool, [[worker-altyapisi]] deseni)
    → SpeechToTextService (whisper.cpp model yaşam döngüsü ve çıkarım)
      → model_downloader (ilk kullanımda HTTPS atomik indirme)
      → pywhispercpp + sounddevice
```

- `presentation/qml/components/VoiceInputButton.qml` — mikrofon butonu; `AppTextInput` içinde `showVoiceInput: true` ile görünür. `isActive` (kayıt) ve `isBusy` (indirme/yükleme/yazıya çevirme) durumlarını görselleştirir.
- `presentation/viewmodels/voice_bridge.py::VoiceBridge` (`isListening`, `isProcessing`, `statusText`, `partialText`, `toggleListeningFor(ownerId)`, `activeOwner`, `textTranscribed`) worker'ı yönetir.
- `core/workers/transcription_worker.py` — `TranscriptionWorker(QRunnable)` + `TranscriptionSignals(QObject)` (`started`, `state_changed`, `download_progress`, `partial`, `final`, `error`, `finished`). Azami kayıt süresi 120 saniyedir (`MAX_RECORDING_SECONDS`).
- `services/speech/speech_to_text_service.py` — `SpeechToTextService`: GGML modelini **lazy** yükler (`ensure_loaded()`), `transcribe(audio)` ile 16 kHz mono `float32` ses dizisini Türkçe metne çevirir. Kısa (< 0.3 sn) ve sessiz (RMS eşiği altı) kayıtları eler, parantez içi gürültü etiketlerini temizler. PyInstaller `--windowed` modunda `sys.stderr is None` hatasını önlemek için `redirect_whispercpp_logs_to=False` kullanılır.
- `services/speech/model_downloader.py` — yalnızca `https://` ve Hugging Face host'larından `.part` dosyasına indirip boyut kontrolü sonrası atomik taşır; iptalde `.part` dosyasını temizler.
- DI: `app/di_registries.py` → `ServiceRegistry.speech_to_text` (`@cached_property`); `app/di_container.py` → `DIContainer.speech_service` property ([[di-container]] desenine uyumlu).

## Akış

1. Kullanıcı 🎤 butona tıklar → `VoiceBridge.toggleListeningFor(ownerId)` → `TranscriptionWorker` oluşturulup `QThreadPool`'a verilir.
2. Model diskte yoksa worker `"downloading"` durumuna geçer; ilk kullanımda model `%LOCALAPPDATA%\ProjeTakip\models\` klasörüne indirilir (butona tekrar tıklamak indirmeyi iptal eder).
3. Model hazır olunca `sounddevice.InputStream(samplerate=16000, blocksize=1600, dtype="float32", channels=1)` açılır; `state_changed("recording")` ve `started` yayılır.
4. Tekrar tıklama (veya 120 sn dolması) → `worker.stop()` → toplanan ses tek `np.ndarray` olarak birleştirilir → `state_changed("transcribing")` → `service.transcribe(audio)` → boş değilse `final` sinyali.
5. `VoiceBridge` `final` sinyalinde `textTranscribed` yayar. Yalnızca `VoiceBridge.activeOwner` kimliğine sahip düğme metni hedef alanına ekler (önceki metin boşlukla bitmiyorsa boşluk koyar).

## Model

- Birincil yol: `app/config.py` → `WHISPER_MODEL_PATH = DATA_DIR / "models" / "ggml-large-v3-turbo-q5_0.bin"` (~574 MB, uygulama güncellemelerinde silinmez).
- İkincil yol (geliştirici kolaylığı): `resources/models/ggml-large-v3-turbo-q5_0.bin` (`LEGACY_RESOURCES_MODELS_DIR`).
- İndirme adresi: `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin`.

## Hata yolları

- `core/exceptions/speech_exceptions.py`: `SpeechRecognitionError` (taban), `SpeechModelNotFoundError` (model yok/indirilemedi/geçersiz veya `pywhispercpp` eksik), `MicrophoneUnavailableError` (cihaz açılamadı — `sounddevice.PortAudioError`), `SpeechDownloadCancelledError` (kullanıcı indirmeyi iptal etti; hata toast'ı gösterilmez).
- Hatalar Worker içinde yakalanır → `error` sinyali → `VoiceBridge._on_error` → `EventBus.publish("toast.show", ...)`; stack trace kullanıcıya gösterilmez, UI thread bloklanmaz.

## Bağımlılıklar

`pyproject.toml` / `requirements.txt`: `pywhispercpp>=1.5.3`, `numpy>=1.26.0`, `sounddevice>=0.4.6`.

## Kapsam

Mikrofon butonu `AppTextInput`'ta `showVoiceInput: true` olan alanlarda görünür (görev/fikir/not/karar/kaynak başlık ve açıklama alanları, memo editörü, Görev listesinin altındaki hızlı görev ekleme alanı).

## Kapsam Dışı (sonraki iterasyon)

- Ayarlardan farklı Whisper model boyutu seçebilme (`small-q5_1`, `medium-q5_0`, `large-v3-turbo-q5_0`).
- Kayıt sırasında canlı ara metin (streaming partial) önizlemesi.

İlgili: [[worker-altyapisi]], [[di-container]], [[ikon-yonetimi]], [[log]]
