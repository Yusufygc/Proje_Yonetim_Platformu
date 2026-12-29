import QtQuick 2.15
import QtQuick.Controls 2.15
import "../components"

Rectangle {
    id: voiceBtnRoot

    property var target: null // Hedef TextInput veya TextArea
    signal transcriptReceived(string text)

    // Dikte sonucu tüm düğmelere yayınlanır; yalnızca dinlemeyi başlatan düğme metni alır.
    property string ownerId: "voice-" + Math.random().toString(36).slice(2)
    property int _draftStart: -1
    property int _draftLength: 0
    property string _draftInserted: ""
    readonly property bool isActive: voiceBridge && voiceBridge.isListening && voiceBridge.activeOwner === ownerId
    readonly property bool isBusy: voiceBridge && voiceBridge.isProcessing && voiceBridge.activeOwner === ownerId
    readonly property string statusOnlyText: (isActive || isBusy) ? voiceBridge.statusText : ""
    readonly property string livePreviewText: (isActive || isBusy) ? (voiceBridge.partialText || voiceBridge.statusText) : ""

    function _clearDraft() {
        if (voiceBtnRoot._draftStart >= 0 && voiceBtnRoot.target) {
            var current = voiceBtnRoot.target.text || "";
            var end = voiceBtnRoot._draftStart + voiceBtnRoot._draftLength;
            if (current.substr(voiceBtnRoot._draftStart, voiceBtnRoot._draftLength) === voiceBtnRoot._draftInserted) {
                if (typeof voiceBtnRoot.target.remove === "function") {
                    voiceBtnRoot.target.remove(voiceBtnRoot._draftStart, end);
                } else {
                    voiceBtnRoot.target.text = current.slice(0, voiceBtnRoot._draftStart) + current.slice(end);
                }
            }
        }
        voiceBtnRoot._draftStart = -1;
        voiceBtnRoot._draftLength = 0;
        voiceBtnRoot._draftInserted = "";
    }

    function _insertAtEnd(text, asDraft) {
        if (!voiceBtnRoot.target) return;
        var current = voiceBtnRoot.target.text || "";
        var prefix = (current.length > 0 && !current.endsWith(" ") && !current.endsWith("\n")) ? " " : "";
        var inserted = prefix + text;
        if (asDraft) {
            voiceBtnRoot._draftStart = current.length;
            voiceBtnRoot._draftLength = inserted.length;
            voiceBtnRoot._draftInserted = inserted;
        }
        if (typeof voiceBtnRoot.target.insert === "function") {
            voiceBtnRoot.target.insert(current.length, inserted);
        } else {
            voiceBtnRoot.target.text = current + inserted;
        }
        if (voiceBtnRoot.target.cursorPosition !== undefined) {
            voiceBtnRoot.target.cursorPosition = current.length + inserted.length;
        }
    }

    function _applyDraft(text) {
        voiceBtnRoot._clearDraft();
        var cleaned = (text || "").trim();
        if (cleaned.length > 0) {
            voiceBtnRoot._insertAtEnd(cleaned, true);
        }
    }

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
        function onPartialChanged(text) {
            if (voiceBridge.activeOwner !== voiceBtnRoot.ownerId) return;
            voiceBtnRoot._applyDraft(text);
        }
        function onTextTranscribed(text) {
            if (voiceBridge.activeOwner !== voiceBtnRoot.ownerId) return;
            voiceBtnRoot._clearDraft();
            voiceBtnRoot.transcriptReceived(text);
            if (voiceBtnRoot.target) {
                voiceBtnRoot._insertAtEnd(text, false);
            }
        }
        function onListeningChanged() {
            if (!voiceBtnRoot.isActive && !voiceBtnRoot.isBusy) {
                voiceBtnRoot._clearDraft();
            }
        }
        function onProcessingChanged() {
            if (!voiceBtnRoot.isActive && !voiceBtnRoot.isBusy) {
                voiceBtnRoot._clearDraft();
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
