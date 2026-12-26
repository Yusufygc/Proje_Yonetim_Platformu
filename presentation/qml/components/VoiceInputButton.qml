import QtQuick 2.15
import QtQuick.Controls 2.15
import "../components"

Rectangle {
    id: voiceBtnRoot

    property var target: null // Hedef TextInput veya TextArea
    signal transcriptReceived(string text)

    // Dikte sonucu tüm düğmelere yayınlanır; yalnızca dinlemeyi başlatan düğme metni alır.
    property string ownerId: "voice-" + Math.random().toString(36).slice(2)
    readonly property bool isActive: voiceBridge && voiceBridge.isListening && voiceBridge.activeOwner === ownerId
    readonly property bool isBusy: voiceBridge && voiceBridge.isProcessing && voiceBridge.activeOwner === ownerId
    readonly property string livePreviewText: (isActive || isBusy) ? (voiceBridge.partialText || voiceBridge.statusText) : ""

    width: 32
    height: 32
    radius: 6
    color: {
        if (voiceBtnRoot.isActive) return Qt.rgba(0.93, 0.27, 0.27, 0.2);
        if (voiceBtnRoot.isBusy) return Qt.rgba(0.22, 0.74, 0.97, 0.16);
        if (mouseArea.containsMouse) return themeBridge.surfaceRaised;
        return "transparent";
    }
    border.width: 1
    border.color: {
        if (voiceBtnRoot.isActive) return themeBridge.danger;
        if (voiceBtnRoot.isBusy) return themeBridge.accentStart;
        return themeBridge.border;
    }

    AppIcon {
        name: "mic"
        size: 16
        color: {
            if (voiceBtnRoot.isActive) return themeBridge.danger;
            if (voiceBtnRoot.isBusy) return themeBridge.accentStart;
            return themeBridge.textSecondary;
        }
        anchors.centerIn: parent
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: voiceBridge.toggleListeningFor(voiceBtnRoot.ownerId)
    }

    Connections {
        target: voiceBridge
        function onTextTranscribed(text) {
            if (voiceBridge.activeOwner !== voiceBtnRoot.ownerId) return;
            voiceBtnRoot.transcriptReceived(text);
            if (voiceBtnRoot.target) {
                var current = voiceBtnRoot.target.text || "";
                if (current.length > 0 && !current.endsWith(" ")) {
                    voiceBtnRoot.target.text = current + " " + text;
                } else {
                    voiceBtnRoot.target.text = current + text;
                }
            }
        }
    }

    ToolTip.visible: mouseArea.containsMouse
    ToolTip.text: {
        if (voiceBtnRoot.isBusy) {
            return voiceBridge.statusText || i18nBridge.tr("voice_processing_tooltip", "Yazıya çevriliyor...");
        }
        if (voiceBtnRoot.isActive) {
            return i18nBridge.tr("voice_stop_tooltip", "Dinlemeyi durdur");
        }
        return i18nBridge.tr("voice_start_tooltip", "Sesle yaz (Mikrofon)");
    }
    ToolTip.delay: 300
}
