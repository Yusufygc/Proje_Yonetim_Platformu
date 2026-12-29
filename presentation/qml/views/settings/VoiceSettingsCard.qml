import QtQuick 2.15
import "../../components"

// Ayarlar ekranı sesli komut (dikte) model seçim kartı.
AppCard {
    id: root
    height: voiceCol.implicitHeight + 32

    Column {
        id: voiceCol
        anchors.fill: parent
        spacing: 12

        Text {
            text: i18nBridge.tr("settings_voice_section", "Sesli Komut (Dikte)")
            font.pixelSize: 15
            font.weight: Font.DemiBold
            color: themeBridge.textPrimary
        }

        Flow {
            width: parent.width
            spacing: 12

            Text {
                text: i18nBridge.tr("settings_voice_model_label", "Ses Modeli:")
                font.pixelSize: 13
                color: themeBridge.textSecondary
                height: 36
                verticalAlignment: Text.AlignVCenter
                width: 100
            }

            AppButton {
                text: i18nBridge.tr("settings_voice_model_fast", "Hızlı (Small · ~181 MB)")
                variant: settingsViewModel.speechModel === "fast" ? "primary" : "secondary"
                onClicked: settingsViewModel.setSpeechModel("fast")
            }

            AppButton {
                text: i18nBridge.tr("settings_voice_model_accurate", "Yüksek Doğruluk (Turbo · ~547 MB)")
                variant: settingsViewModel.speechModel === "accurate" ? "primary" : "secondary"
                onClicked: settingsViewModel.setSpeechModel("accurate")
            }
        }

        Text {
            width: parent.width
            text: i18nBridge.tr(
                "settings_voice_model_hint",
                "Hızlı model ~0.6–1 sn'de yazar; Yüksek Doğruluk Türkçe teknik terimlerde daha isabetlidir (~2–2.5 sn). İlk kullanımda seçili model otomatik indirilir."
            )
            font.pixelSize: 12
            color: themeBridge.textMuted
            wrapMode: Text.WordWrap
        }
    }
}
