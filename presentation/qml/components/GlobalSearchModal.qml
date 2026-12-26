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

    MouseArea {
        anchors.fill: parent
        onClicked: {
            searchViewModel.clear();
            navBridge.closeSearch();
        }
    }

    Shortcut {
        sequence: "Escape"
        enabled: searchModalRoot.visible
        onActivated: {
            searchViewModel.clear();
            navBridge.closeSearch();
        }
    }

    Rectangle {
        id: dialogCard
        width: Math.min(640, parent.width - 48)
        height: 420
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: 80
        radius: 12
        color: themeBridge.surface
        border.width: 1
        border.color: themeBridge.accentStart

        MouseArea {
            anchors.fill: parent
            // Tıklamanın arkadaki karartma katmanına geçmesini engelle
        }

        Column {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 12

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

                        onTextChanged: searchViewModel.search(text)

                        Keys.onEscapePressed: {
                            searchViewModel.clear();
                            navBridge.closeSearch();
                        }

                        Keys.onReturnPressed: {
                            if (searchViewModel.count > 0) {
                                var first = searchViewModel.results[0];
                                searchViewModel.selectItem(first.type, first.id);
                            }
                        }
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

            // Ayraç
            Rectangle {
                width: parent.width
                height: 1
                color: themeBridge.border
            }

            // Arama İpucu / Sonuç Alanı
            Item {
                width: parent.width
                height: parent.height - 76

                // 1. Yazı Yokken Hızlı Komutlar & Gezinme
                Column {
                    id: quickCmdCol
                    anchors.fill: parent
                    spacing: 6
                    visible: !searchInput.text
                    property int hoveredCmdIndex: -1

                    onVisibleChanged: {
                        if (!visible) hoveredCmdIndex = -1;
                    }

                    Text {
                        text: i18nBridge.tr("search_quick_actions", "Hızlı Komutlar").toUpperCase()
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        color: themeBridge.textMuted
                        leftPadding: 8
                        bottomPadding: 2
                    }

                    Repeater {
                        model: [
                            { "key": "new_project", "icon": "plus", "label": i18nBridge.tr("search_cmd_new_project", "Yeni Proje Oluştur"), "shortcut": "Ctrl+N" },
                            { "key": "projects", "icon": "folder", "label": i18nBridge.tr("nav_projects", "Projeler"), "shortcut": "" },
                            { "key": "tasks", "icon": "square-check", "label": i18nBridge.tr("nav_tasks", "Görevler"), "shortcut": "" },
                            { "key": "ideas", "icon": "lightbulb", "label": i18nBridge.tr("nav_ideas", "Fikirler"), "shortcut": "" },
                            { "key": "memo", "icon": "note-sticky", "label": i18nBridge.tr("nav_memo", "Notlarım"), "shortcut": "" },
                            { "key": "analytics", "icon": "chart-bar", "label": i18nBridge.tr("nav_analytics", "Analitik"), "shortcut": "" },
                            { "key": "toggle_theme", "icon": themeBridge.isDark ? "sun" : "moon", "label": i18nBridge.tr("search_cmd_toggle_theme", "Temayı Değiştir (Açık / Koyu)"), "shortcut": "" }
                        ]

                        Rectangle {
                            width: parent.width
                            height: 40
                            radius: 8
                            readonly property bool isHovered: quickCmdCol.hoveredCmdIndex === index
                            color: isHovered ? (themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt) : "transparent"

                            HoverHandler {
                                onHoveredChanged: {
                                    if (hovered) quickCmdCol.hoveredCmdIndex = index;
                                    else if (quickCmdCol.hoveredCmdIndex === index) quickCmdCol.hoveredCmdIndex = -1;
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
                                        visible: modelData.shortcut === "" && parent.parent.parent.isHovered
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        name: "corner-down-left"
                                        size: 12
                                        color: themeBridge.textMuted
                                    }
                                }
                            }

                            MouseArea {
                                id: cmdMouse
                                anchors.fill: parent
                                hoverEnabled: false
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    var k = modelData.key;
                                    searchViewModel.clear();
                                    navBridge.closeSearch();
                                    if (k === "new_project") {
                                        navBridge.createNewProject();
                                    } else if (k === "toggle_theme") {
                                        themeBridge.toggleTheme();
                                    } else {
                                        navBridge.navigateTo(k);
                                    }
                                }
                            }
                        }
                    }
                }

                // 2. Sonuç Bulunamadı
                Column {
                    anchors.centerIn: parent
                    spacing: 8
                    visible: searchInput.text.length >= 2 && searchViewModel.count === 0 && !searchViewModel.isSearching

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
                        property int hoveredResultIndex: -1

                        Repeater {
                            model: searchViewModel.results

                            Rectangle {
                                width: parent.width
                                height: 54
                                radius: 8
                                readonly property bool isHovered: searchResCol.hoveredResultIndex === index
                                color: isHovered ? (themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt) : "transparent"

                                HoverHandler {
                                    onHoveredChanged: {
                                        if (hovered) searchResCol.hoveredResultIndex = index;
                                        else if (searchResCol.hoveredResultIndex === index) searchResCol.hoveredResultIndex = -1;
                                    }
                                }

                                Row {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 12

                                    // Tür İkonu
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

                                    // Başlık ve Açıklama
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
                                        visible: parent.parent.isHovered
                                    }
                                }

                                MouseArea {
                                    id: resMouse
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
            searchInput.text = "";
            searchViewModel.clear();
            searchInput.forceActiveFocus();
        }
    }
}
