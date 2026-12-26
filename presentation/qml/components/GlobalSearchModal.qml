import QtQuick 2.15
import QtQuick.Controls 2.15
import "../components"
import "../theme"

Rectangle {
    id: searchModalRoot
    anchors.fill: parent
    color: Qt.rgba(0, 0, 0, 0.65)
    visible: navBridge.searchModalOpen
    z: 9999

    property int selectedIndex: 0
    property string captureMode: "" // "" | "task" | "idea"
    // Enter, bekleyen arama sonuçlanmadan basıldıysa sonuç gelince çalıştırılır.
    property bool activateWhenReady: false

    readonly property var quickCommands: [
        { "key": "quick_task", "icon": "square-check", "label": i18nBridge.tr("search_cmd_quick_task", "Hızlı Görev Ekle"), "shortcut": "" },
        { "key": "quick_idea", "icon": "lightbulb", "label": i18nBridge.tr("search_cmd_quick_idea", "Hızlı Fikir Ekle"), "shortcut": "" },
        { "key": "new_project", "icon": "plus", "label": i18nBridge.tr("search_cmd_new_project", "Yeni Proje Oluştur"), "shortcut": "Ctrl+N" },
        { "key": "projects", "icon": "folder", "label": i18nBridge.tr("nav_projects", "Projeler"), "shortcut": "" },
        { "key": "tasks", "icon": "square-check", "label": i18nBridge.tr("nav_tasks", "Görevler"), "shortcut": "" },
        { "key": "ideas", "icon": "lightbulb", "label": i18nBridge.tr("nav_ideas", "Fikirler"), "shortcut": "" },
        { "key": "memo", "icon": "note-sticky", "label": i18nBridge.tr("nav_memo", "Notlarım"), "shortcut": "" },
        { "key": "analytics", "icon": "chart-bar", "label": i18nBridge.tr("nav_analytics", "Analitik"), "shortcut": "" },
        { "key": "toggle_theme", "icon": themeBridge.isDark ? "sun" : "moon", "label": i18nBridge.tr("search_cmd_toggle_theme", "Temayı Değiştir (Açık / Koyu)"), "shortcut": "" }
    ]

    function stopActiveVoice() {
        if (voiceBridge && voiceBridge.isListening) {
            voiceBridge.stopListening()
        }
    }

    function closeModal() {
        stopActiveVoice()
        captureMode = ""
        searchViewModel.clear()
        navBridge.closeSearch()
    }

    function handleEscape() {
        if (captureMode !== "") {
            stopActiveVoice()
            captureMode = ""
            Qt.callLater(function() { searchInput.forceActiveFocus() })
            return
        }
        closeModal()
    }

    function activeCount() {
        return !searchInput.text ? quickCommands.length : searchViewModel.count
    }

    function moveSelection(delta) {
        var n = activeCount()
        if (n <= 0) return
        selectedIndex = (selectedIndex + delta + n) % n
    }

    function runCommand(key) {
        if (key === "quick_task") {
            captureMode = "task"
            quickCapture.reset()
            quickCapture.focusInput()
            return
        }
        if (key === "quick_idea") {
            captureMode = "idea"
            quickCapture.reset()
            quickCapture.focusInput()
            return
        }
        searchViewModel.clear()
        navBridge.closeSearch()
        if (key === "new_project") {
            navBridge.createNewProject()
        } else if (key === "toggle_theme") {
            themeBridge.toggleTheme()
        } else {
            navBridge.navigateTo(key)
        }
    }

    function scheduleSearch(text) {
        activateWhenReady = false
        if (text.trim().length < 2) {
            searchDebounce.stop()
            searchViewModel.clear()
            return
        }
        searchDebounce.restart()
    }

    function activateSelected() {
        if (searchDebounce.running) {
            searchDebounce.stop()
            activateWhenReady = true
            searchViewModel.search(searchInput.text)
            return
        }
        if (!searchInput.text) {
            if (selectedIndex >= 0 && selectedIndex < quickCommands.length) {
                runCommand(quickCommands[selectedIndex].key)
            }
            return
        }
        if (searchViewModel.count > 0) {
            var idx = Math.max(0, Math.min(selectedIndex, searchViewModel.count - 1))
            var item = searchViewModel.results[idx]
            searchViewModel.selectItem(item.type, item.id)
        }
    }

    Timer {
        id: searchDebounce
        interval: 200
        repeat: false
        onTriggered: searchViewModel.search(searchInput.text)
    }

    Connections {
        target: searchViewModel
        function onResultsChanged() {
            searchModalRoot.selectedIndex = 0
            if (!searchModalRoot.activateWhenReady || searchViewModel.isSearching) return
            searchModalRoot.activateWhenReady = false
            if (searchViewModel.count > 0) searchModalRoot.activateSelected()
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: searchModalRoot.closeModal()
    }

    Shortcut {
        sequence: "Escape"
        enabled: searchModalRoot.visible
        onActivated: searchModalRoot.handleEscape()
    }

    Rectangle {
        id: dialogCard
        width: Math.min(640, parent.width - 48)
        height: searchModalRoot.captureMode !== "" ? 290 : 490
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: 80
        radius: 12
        color: themeBridge.surface
        border.width: 1
        border.color: themeBridge.accentStart

        MouseArea {
            anchors.fill: parent
        }

        // Hızlı Görev / Fikir Yakalama Paneli
        QuickCapturePanel {
            id: quickCapture
            anchors.fill: parent
            anchors.margins: 16
            visible: searchModalRoot.captureMode !== ""
            mode: searchModalRoot.captureMode === "" ? "task" : searchModalRoot.captureMode
            onBackRequested: searchModalRoot.handleEscape()
            onSubmitted: searchModalRoot.closeModal()
        }

        // Arama & Hızlı Komut Paleti
        Column {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 12
            visible: searchModalRoot.captureMode === ""

            // Üst Arama Girdisi
            Rectangle {
                width: parent.width
                height: 44
                radius: 8
                color: themeBridge.background
                border.width: 1
                border.color: searchInput.activeFocus ? themeBridge.accentStart : themeBridge.border

                Row {
                    anchors.fill: parent
                    anchors.leftMargin: 12
                    anchors.rightMargin: 12
                    spacing: 8

                    AppIcon {
                        name: "search"
                        size: 18
                        color: themeBridge.textMuted
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    TextInput {
                        id: searchInput
                        width: parent.width - 70
                        anchors.verticalCenter: parent.verticalCenter
                        font.pixelSize: 14
                        color: themeBridge.textPrimary
                        selectByMouse: true
                        clip: true

                        Text {
                            anchors.fill: parent
                            text: i18nBridge.tr("search_placeholder", "Proje, görev veya fikir ara...")
                            color: themeBridge.textMuted
                            font.pixelSize: 14
                            visible: !searchInput.text && !searchInput.activeFocus
                        }

                        onTextChanged: {
                            searchModalRoot.selectedIndex = 0
                            searchModalRoot.scheduleSearch(text)
                        }

                        Keys.onEscapePressed: searchModalRoot.handleEscape()
                        Keys.onUpPressed: searchModalRoot.moveSelection(-1)
                        Keys.onDownPressed: searchModalRoot.moveSelection(1)
                        Keys.onReturnPressed: searchModalRoot.activateSelected()
                        Keys.onEnterPressed: searchModalRoot.activateSelected()
                    }

                    Text {
                        text: "ESC"
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                        color: themeBridge.textMuted
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 1
                color: themeBridge.border
            }

            Item {
                width: parent.width
                height: parent.height - 76

                // 1. Yazı Yokken Hızlı Komutlar & Gezinme
                ScrollView {
                    id: cmdScroll
                    anchors.fill: parent
                    contentWidth: availableWidth
                    clip: true
                    visible: !searchInput.text

                    ScrollBar.vertical: AppScrollBar { }

                    Column {
                        id: quickCmdCol
                        width: cmdScroll.availableWidth - 6
                        spacing: 4

                        Text {
                            text: i18nBridge.tr("search_quick_actions", "Hızlı Komutlar").toUpperCase()
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            color: themeBridge.textMuted
                            leftPadding: 8
                            bottomPadding: 2
                        }

                        Repeater {
                            model: searchModalRoot.quickCommands

                            Rectangle {
                                width: parent.width
                                height: 38
                                radius: 8
                                readonly property bool isActive: searchModalRoot.selectedIndex === index
                                color: isActive ? (themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt) : "transparent"

                                HoverHandler {
                                    onHoveredChanged: {
                                        if (hovered) searchModalRoot.selectedIndex = index
                                    }
                                }

                                Row {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 10

                                    Rectangle {
                                        width: 26
                                        height: 26
                                        radius: 6
                                        color: Theme.accentAlpha(themeBridge.currentTheme, 0.12)
                                        anchors.verticalCenter: parent.verticalCenter

                                        AppIcon {
                                            name: modelData.icon
                                            size: 14
                                            color: themeBridge.accentStart
                                            anchors.centerIn: parent
                                        }
                                    }

                                    Text {
                                        text: modelData.label
                                        font.pixelSize: 13
                                        font.weight: Font.Medium
                                        color: themeBridge.textPrimary
                                        width: parent.width - 110
                                        elide: Text.ElideRight
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Item {
                                        width: 60
                                        height: parent.height

                                        Text {
                                            visible: modelData.shortcut !== ""
                                            anchors.right: parent.right
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: modelData.shortcut
                                            font.pixelSize: 10
                                            font.weight: Font.DemiBold
                                            color: themeBridge.textMuted
                                        }

                                        AppIcon {
                                            visible: modelData.shortcut === "" && parent.parent.parent.isActive
                                            anchors.right: parent.right
                                            anchors.verticalCenter: parent.verticalCenter
                                            name: "corner-down-left"
                                            size: 12
                                            color: themeBridge.textMuted
                                        }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: false
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: searchModalRoot.runCommand(modelData.key)
                                }
                            }
                        }
                    }
                }

                // 2. Sonuç Bulunamadı
                Column {
                    anchors.centerIn: parent
                    spacing: 8
                    visible: searchInput.text.length >= 2 && searchViewModel.count === 0
                             && !searchViewModel.isSearching && !searchDebounce.running

                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: i18nBridge.tr("search_not_found", "Eşleşen sonuç bulunamadı.")
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                        color: themeBridge.textSecondary
                    }
                }

                // 3. Sonuç Listesi
                ScrollView {
                    id: searchScroll
                    anchors.fill: parent
                    contentWidth: availableWidth
                    clip: true
                    visible: searchViewModel.count > 0

                    ScrollBar.vertical: AppScrollBar { }

                    Column {
                        id: searchResCol
                        width: searchScroll.availableWidth - 14
                        spacing: 6

                        Repeater {
                            model: searchViewModel.results

                            Rectangle {
                                width: parent.width
                                height: 54
                                radius: 8
                                readonly property bool isActive: searchModalRoot.selectedIndex === index
                                color: isActive ? (themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt) : "transparent"

                                HoverHandler {
                                    onHoveredChanged: {
                                        if (hovered) searchModalRoot.selectedIndex = index
                                    }
                                }

                                Row {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 12

                                    Rectangle {
                                        width: 32
                                        height: 32
                                        radius: 6
                                        color: Theme.accentAlpha(themeBridge.currentTheme, 0.12)
                                        anchors.verticalCenter: parent.verticalCenter

                                        AppIcon {
                                            name: modelData.icon
                                            size: 16
                                            color: modelData.color
                                            anchors.centerIn: parent
                                        }
                                    }

                                    Column {
                                        width: parent.width - 120
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 2

                                        Row {
                                            spacing: 6
                                            AppBadge {
                                                text: modelData.typeLabel
                                                variant: "neutral"
                                            }

                                            Text {
                                                text: modelData.title
                                                font.pixelSize: 13
                                                font.weight: Font.DemiBold
                                                color: themeBridge.textPrimary
                                                elide: Text.ElideRight
                                                maximumLineCount: 1
                                            }
                                        }

                                        Text {
                                            text: modelData.description || i18nBridge.tr("common_no_desc", "Açıklama yok")
                                            font.pixelSize: 11
                                            color: themeBridge.textSecondary
                                            elide: Text.ElideRight
                                            maximumLineCount: 1
                                            width: parent.width
                                        }
                                    }

                                    AppIcon {
                                        name: "corner-down-left"
                                        size: 13
                                        color: themeBridge.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                        visible: parent.parent.isActive
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: false
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: searchViewModel.selectItem(modelData.type, modelData.id)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    onVisibleChanged: {
        if (visible) {
            captureMode = ""
            selectedIndex = 0
            searchInput.text = ""
            searchViewModel.clear()
            searchInput.forceActiveFocus()
        } else {
            searchDebounce.stop()
            activateWhenReady = false
            stopActiveVoice()
            captureMode = ""
        }
    }
}
