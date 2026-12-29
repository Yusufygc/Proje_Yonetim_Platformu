import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"
import "../../theme"

AppCard {
    id: root
    objectName: "memoEditor"
    padding: Theme.spacing.lg
    clip: true

    property var memo: memoViewModel ? memoViewModel.selectedMemo : ({})
    property bool hasMemo: memo && memo.id !== undefined && memo.id !== 0
    property int currentTab: 0
    property int loadedMemoId: 0
    property bool _isLoadingMemo: false
    // Çizim tuvali ağırdır; çizim sekmesi ilk kez açılana kadar oluşturulmaz. O zamana dek kayıtlı
    // çizim burada saklanır ve kaydetme sırasında aynen geri yazılır.
    property string _pendingDrawingJson: ""
    property bool _drawingOpened: false

    onCurrentTabChanged: if (currentTab === 2) _drawingOpened = true
    // Sayfa bellekte kaldığı için bekleyen oto-kayıt sayfadan ayrılırken yazılır.
    onVisibleChanged: if (!visible) root.flushPendingAutoSave()

    signal deleteRequested(int memoId, string memoTitle)

    function prepareForDelete(memoId) {
        if (root.loadedMemoId === memoId) {
            autoSaveTimer.stop()
            root.loadedMemoId = 0
        }
    }

    Timer {
        id: autoSaveTimer
        interval: 800
        repeat: false
        onTriggered: root.autoSaveCurrentMemo()
    }

    Shortcut {
        sequences: [StandardKey.Save]
        enabled: root.visible && root.hasMemo
        onActivated: {
            autoSaveTimer.stop()
            root.saveCurrentMemo()
        }
    }

    Component.onCompleted: root.loadMemoFromViewModel()
    Component.onDestruction: root.flushPendingAutoSave()

    Connections {
        target: memoViewModel
        function onSelectedMemoChanged() {
            root.loadMemoFromViewModel()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spacing.md

        // Not Seçili Değilse Boş Durum
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.hasMemo

            ColumnLayout {
                anchors.centerIn: parent
                spacing: Theme.spacing.md

                AppIcon {
                    name: "note-sticky"
                    size: 48
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignHCenter
                }

                Text {
                    text: i18nBridge.tr("memo_select_prompt", "Düzenlemek için bir not seçin veya yeni oluşturun")
                    font.pixelSize: Theme.typography.sizeH3
                    color: themeBridge.textSecondary
                    Layout.alignment: Qt.AlignHCenter
                }

                AppButton {
                    text: i18nBridge.tr("memo_new_btn", "Yeni Not Ekle")
                    btnVariant: "primary"
                    Layout.alignment: Qt.AlignHCenter
                    onClicked: {
                        if (memoViewModel) memoViewModel.createMemo()
                    }
                }
            }
        }

        // Not Düzenleyici
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.spacing.md
            visible: root.hasMemo

            // Satır 1: Geniş Başlık Girişi + Kaydet (ikincil, oto-kayıt var) + Sil
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spacing.sm

                AppTextInput {
                    id: titleInput
                    objectName: "memoTitleInput"
                    placeholder: i18nBridge.tr("memo_title_placeholder", "Not Başlığı...")
                    Layout.fillWidth: true
                    showVoiceInput: true
                    onTextChanged: root.scheduleAutoSave()
                    onAccepted: {
                        autoSaveTimer.stop()
                        root.saveCurrentMemo()
                    }
                }

                AppButton {
                    text: i18nBridge.tr("action_save", "Kaydet")
                    iconName: "check"
                    btnVariant: "secondary"
                    implicitHeight: 36
                    onClicked: {
                        autoSaveTimer.stop()
                        root.saveCurrentMemo()
                    }
                }

                AppButton {
                    iconName: "trash-2"
                    btnVariant: "danger"
                    implicitWidth: 36
                    implicitHeight: 36
                    onClicked: {
                        if (root.hasMemo) {
                            var displayTitle = titleInput.text.trim() || root.memo.title || i18nBridge.tr("untitled_note", "İsimsiz Not")
                            root.deleteRequested(root.memo.id, displayTitle)
                        }
                    }

                    ToolTip.visible: hovered
                    ToolTip.text: i18nBridge.tr("action_delete", "Sil")
                    ToolTip.delay: 350
                }
            }

            // Satır 2: Segmentli Mod Seçici (Düzenle / Önizleme / Çizim) ve Son Değişiklik
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spacing.md

                Rectangle {
                    Layout.preferredHeight: 34
                    Layout.preferredWidth: modeSwitchRow.implicitWidth + 8
                    radius: Theme.radius.medium
                    color: themeBridge.surfaceAlt
                    border.width: 1
                    border.color: themeBridge.border

                    Row {
                        id: modeSwitchRow
                        anchors.centerIn: parent
                        spacing: 2

                        Repeater {
                            model: [
                                { "idx": 0, "icon": "pencil", "label": i18nBridge.tr("tab_edit_note", "Düzenle") },
                                { "idx": 1, "icon": "eye", "label": i18nBridge.tr("tab_preview_note", "Önizleme") },
                                { "idx": 2, "icon": "pen-tool", "label": i18nBridge.tr("tab_drawing_note", "Çizim") }
                            ]

                            Rectangle {
                                id: tabPill
                                readonly property bool isActive: root.currentTab === modelData.idx
                                width: tabPillRow.implicitWidth + 18
                                height: 26
                                radius: 6
                                color: isActive ? themeBridge.surfaceRaised : (tabPillMouse.containsMouse ? themeBridge.hoverOverlay : "transparent")
                                border.width: isActive ? 1 : 0
                                border.color: themeBridge.border

                                Row {
                                    id: tabPillRow
                                    anchors.centerIn: parent
                                    spacing: 6

                                    AppIcon {
                                        name: modelData.icon
                                        size: 13
                                        color: tabPill.isActive ? themeBridge.accentStart : themeBridge.textSecondary
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: modelData.label
                                        font.pixelSize: 12
                                        font.weight: tabPill.isActive ? Font.DemiBold : Font.Normal
                                        color: tabPill.isActive ? themeBridge.textPrimary : themeBridge.textSecondary
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                MouseArea {
                                    id: tabPillMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.currentTab = modelData.idx
                                }
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    text: memoViewModel && memoViewModel.selectedMemoUpdatedAt
                          ? (i18nBridge.tr("label_last_modified", "Son Değişiklik:") + " " + memoViewModel.selectedMemoUpdatedAt)
                          : ""
                    font.pixelSize: Theme.typography.sizeSmall
                    color: themeBridge.textMuted
                    elide: Text.ElideLeft
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: themeBridge.border
            }

            // Sekme 0: Markdown Düzenleyici
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: Theme.spacing.xs
                visible: root.currentTab === 0

                // Biçimlendirme Araç Çubuğu
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spacing.xs

                    AppButton {
                        text: "H"
                        btnVariant: "secondary"
                        implicitWidth: 28
                        implicitHeight: 28
                        onClicked: insertFormatting("### ", "")
                    }

                    AppButton {
                        text: "B"
                        btnVariant: "secondary"
                        implicitWidth: 28
                        implicitHeight: 28
                        onClicked: insertFormatting("**", "**")
                    }

                    AppButton {
                        text: "I"
                        btnVariant: "secondary"
                        implicitWidth: 28
                        implicitHeight: 28
                        onClicked: insertFormatting("*", "*")
                    }

                    AppButton {
                        text: "•"
                        btnVariant: "secondary"
                        implicitWidth: 28
                        implicitHeight: 28
                        onClicked: insertFormatting("\n- ", "")
                    }

                    AppButton {
                        text: "1."
                        btnVariant: "secondary"
                        implicitWidth: 28
                        implicitHeight: 28
                        onClicked: insertFormatting("\n1. ", "")
                    }

                    AppButton {
                        text: "</>"
                        btnVariant: "secondary"
                        implicitWidth: 32
                        implicitHeight: 28
                        onClicked: insertFormatting("`", "`")
                    }

                    AppButton {
                        iconName: "image"
                        btnVariant: "secondary"
                        implicitWidth: 32
                        implicitHeight: 28
                        onClicked: {
                            if (memoViewModel) {
                                var imgUrl = memoViewModel.pickAndSaveImage()
                                if (imgUrl && imgUrl.length > 0) {
                                    root.insertFormatting("\n![Görsel](" + imgUrl + ")\n", "")
                                }
                            }
                        }
                    }

                    VoiceInputButton {
                        id: bodyVoiceBtn
                        target: bodyInput
                        width: 28
                        height: 28
                    }

                    Item { Layout.fillWidth: true }
                }

                Row {
                    Layout.fillWidth: true
                    spacing: 6
                    visible: bodyVoiceBtn.statusOnlyText !== ""

                    Rectangle {
                        width: 6
                        height: 6
                        radius: 3
                        anchors.verticalCenter: parent.verticalCenter
                        color: bodyVoiceBtn.isActive ? themeBridge.danger : themeBridge.accentStart
                    }

                    Text {
                        width: parent.width - 12
                        text: bodyVoiceBtn.statusOnlyText
                        color: themeBridge.textMuted
                        font.pixelSize: 12
                        font.italic: true
                        elide: Text.ElideLeft
                    }
                }

                ScrollView {
                    id: editScroll
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: availableWidth
                    clip: true

                    ScrollBar.vertical: AppScrollBar { }

                    TextArea {
                        id: bodyInput
                        width: editScroll.availableWidth
                        placeholderText: i18nBridge.tr("memo_markdown_placeholder", "Notlarınızı Markdown formatında buraya yazın (örn: # Başlık, **kalın**, - liste)...")
                        color: themeBridge.textPrimary
                        font.pixelSize: Theme.typography.sizeBody
                        font.family: Theme.typography.fontFamily
                        textFormat: TextEdit.PlainText
                        wrapMode: TextEdit.Wrap
                        selectByMouse: true
                        rightPadding: 16
                        background: Rectangle {
                            color: "transparent"
                        }
                        onTextChanged: root.scheduleAutoSave()

                        Keys.onPressed: function(event) {
                            if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_V) {
                                if (memoViewModel && memoViewModel.hasClipboardImage()) {
                                    var imgUrl = memoViewModel.saveClipboardImage()
                                    if (imgUrl && imgUrl.length > 0) {
                                        root.insertFormatting("\n![Görsel](" + imgUrl + ")\n", "")
                                        event.accepted = true
                                        return
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Sekme 1: Markdown Önizleme
            ScrollView {
                id: previewScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: availableWidth
                clip: true
                visible: root.currentTab === 1

                ScrollBar.vertical: AppScrollBar { }

                Text {
                    id: markdownPreview
                    width: Math.max(0, previewScroll.availableWidth - (previewScroll.contentHeight > previewScroll.height ? 12 : 0))
                    // Markdown yalnızca önizleme açıkken işlenir; her tuş vuruşunda değil.
                    text: root.currentTab !== 1 ? ""
                        : (bodyInput.text.trim().length > 0 ? bodyInput.text
                           : ("*" + i18nBridge.tr("memo_empty_preview", "Önizlenecek içerik bulunmuyor...") + "*"))
                    textFormat: Text.MarkdownText
                    font.pixelSize: Theme.typography.sizeBody
                    font.family: Theme.typography.fontFamily
                    color: themeBridge.textPrimary
                    wrapMode: Text.Wrap
                    lineHeight: 1.4
                }
            }

            // Sekme 2: Çizim Tuvali
            Loader {
                id: drawingCanvasLoader
                objectName: "drawingCanvasLoader"
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.currentTab === 2
                active: root._drawingOpened
                source: "DrawingCanvas.qml"
                onLoaded: item.loadDrawingJson(root._pendingDrawingJson)
            }

            Connections {
                target: drawingCanvasLoader.item
                function onDrawingModified() {
                    root._pendingDrawingJson = drawingCanvasLoader.item.getDrawingJson()
                    root.scheduleAutoSave()
                }
            }
        }
    }

    function getDrawingJson() {
        return drawingCanvasLoader.item ? drawingCanvasLoader.item.getDrawingJson() : root._pendingDrawingJson
    }

    function loadDrawingJson(json) {
        root._pendingDrawingJson = json
        if (drawingCanvasLoader.item) drawingCanvasLoader.item.loadDrawingJson(json)
    }

    function insertFormatting(prefix, suffix) {
        var start = bodyInput.selectionStart
        var end = bodyInput.selectionEnd
        var txt = bodyInput.text
        if (start !== end) {
            var selected = txt.substring(start, end)
            bodyInput.text = txt.substring(0, start) + prefix + selected + suffix + txt.substring(end)
            bodyInput.select(start + prefix.length, start + prefix.length + selected.length)
        } else {
            var pos = bodyInput.cursorPosition
            bodyInput.insert(pos, prefix + suffix)
            bodyInput.cursorPosition = pos + prefix.length
        }
        bodyInput.forceActiveFocus()
    }

    function scheduleAutoSave() {
        if (!root._isLoadingMemo && root.hasMemo && root.loadedMemoId > 0) {
            autoSaveTimer.restart()
        }
    }

    function flushPendingAutoSave() {
        if (autoSaveTimer.running && memoViewModel && root.loadedMemoId > 0) {
            autoSaveTimer.stop()
            memoViewModel.autoSaveMemo(root.loadedMemoId, titleInput.text, bodyInput.text, root.getDrawingJson())
        }
    }

    function loadMemoFromViewModel() {
        var nextId = root.hasMemo ? root.memo.id : 0
        if (nextId === root.loadedMemoId) {
            return
        }
        if (root.loadedMemoId > 0) {
            root.flushPendingAutoSave()
        }
        root._isLoadingMemo = true
        if (memoViewModel && root.hasMemo) {
            root.loadedMemoId = root.memo.id
            titleInput.text = root.memo.title || ""
            bodyInput.text = root.memo.body || ""
            root.loadDrawingJson(root.memo.drawingData || "")
        } else {
            autoSaveTimer.stop()
            root.loadedMemoId = 0
            titleInput.text = ""
            bodyInput.text = ""
            root.loadDrawingJson("")
        }
        root._isLoadingMemo = false
    }

    function autoSaveCurrentMemo() {
        if (!root._isLoadingMemo && memoViewModel && root.hasMemo && root.loadedMemoId > 0) {
            memoViewModel.autoSaveMemo(root.loadedMemoId, titleInput.text, bodyInput.text, root.getDrawingJson())
        }
    }

    function saveCurrentMemo() {
        if (memoViewModel && root.hasMemo) {
            memoViewModel.saveMemo(root.memo.id, titleInput.text, bodyInput.text, root.getDrawingJson())
        }
    }
}
