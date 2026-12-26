import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"

// Projeler sayfası üst araç çubuğu: başlık, arama, görünüm modları, odak modu, durum filtreleri ve sıralama.
ColumnLayout {
    id: root

    property string viewMode: "split" // "split" | "grid" | "table"
    property bool listCollapsed: false
    property string activeStatusFilter: "ALL"
    property alias searchQuery: searchInput.text

    signal viewModeSelected(string mode)
    signal toggleListRequested()
    signal statusFilterSelected(string status)
    signal searchTextChanged(string query)
    signal sortSelected(string sortKey)
    signal createProjectRequested()

    readonly property bool compactMode: width < 960
    readonly property var statusCounts: projectViewModel && projectViewModel.model ? projectViewModel.model.statusCounts : ({})
    readonly property int totalProjects: projectViewModel && projectViewModel.model ? projectViewModel.model.totalCount : 0

    spacing: Theme.spacing.sm

    function clearSearch() {
        searchInput.text = "";
    }

    function _countText(count) {
        return i18nBridge.tr("projects_count_label", "{count} proje").replace("{count}", String(count));
    }

    // Satır 1: Başlık, Arama, Görünüm Modu, Odak Modu ve Yeni Proje CTA
    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.spacing.sm

        RowLayout {
            spacing: Theme.spacing.sm

            AppIcon {
                name: "folder"
                size: 22
                color: themeBridge.accentStart
                Layout.alignment: Qt.AlignVCenter
            }

            Text {
                text: i18nBridge.tr("nav_projects", "Projeler")
                font.pixelSize: Theme.typography.sizeH2
                font.weight: Theme.typography.weightBold
                color: themeBridge.textPrimary
                Layout.alignment: Qt.AlignVCenter
            }

            Text {
                text: root._countText(root.totalProjects)
                font.pixelSize: 12
                font.weight: Font.Medium
                color: themeBridge.textMuted
                Layout.alignment: Qt.AlignVCenter
                Layout.leftMargin: 2
            }
        }

        Item { Layout.fillWidth: true }

        // Arama kutusu
        Rectangle {
            Layout.fillWidth: true
            Layout.minimumWidth: 150
            Layout.maximumWidth: 280
            Layout.preferredWidth: 240
            Layout.preferredHeight: 36
            radius: Theme.radius.medium
            color: themeBridge.surface
            border.width: 1
            border.color: searchInput.activeFocus ? themeBridge.accentStart : themeBridge.border

            Behavior on border.color { ColorAnimation { duration: Theme.animation.fast } }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 8
                spacing: 6

                AppIcon {
                    name: "search"
                    size: 15
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignVCenter
                }

                TextInput {
                    id: searchInput
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textPrimary
                    selectByMouse: true
                    clip: true
                    onTextChanged: root.searchTextChanged(text)

                    Text {
                        anchors.fill: parent
                        verticalAlignment: Text.AlignVCenter
                        text: i18nBridge.tr("projects_search_placeholder", "Projelerde ara...")
                        color: themeBridge.textMuted
                        font.pixelSize: Theme.typography.sizeBody
                        elide: Text.ElideRight
                        visible: !searchInput.text && !searchInput.activeFocus
                    }
                }

                AppButton {
                    visible: searchInput.text.length > 0
                    iconName: "x"
                    iconSize: 13
                    variant: "ghost"
                    implicitWidth: 24
                    implicitHeight: 24
                    onClicked: searchInput.text = ""
                    Layout.alignment: Qt.AlignVCenter
                }
            }
        }

        // Görünüm Modu Seçici (Bölünmüş / Kartlar / Tablo)
        Rectangle {
            Layout.preferredHeight: 36
            Layout.preferredWidth: modeRow.implicitWidth + 8
            Layout.alignment: Qt.AlignVCenter
            radius: Theme.radius.medium
            color: themeBridge.surfaceAlt
            border.width: 1
            border.color: themeBridge.border

            Row {
                id: modeRow
                anchors.centerIn: parent
                spacing: 2

                Repeater {
                    model: [
                        { "key": "split", "icon": "columns", "label": i18nBridge.tr("projects_view_split", "Bölünmüş") },
                        { "key": "grid", "icon": "layout-grid", "label": i18nBridge.tr("projects_view_grid", "Kartlar") },
                        { "key": "table", "icon": "list", "label": i18nBridge.tr("projects_view_table", "Tablo") }
                    ]

                    Rectangle {
                        id: modeBtn
                        readonly property bool isActive: root.viewMode === modelData.key
                        width: modeContent.implicitWidth + (root.compactMode ? 12 : 16)
                        height: 28
                        radius: 6
                        color: isActive ? themeBridge.surfaceRaised : (modeMouse.containsMouse ? themeBridge.hoverOverlay : "transparent")
                        border.width: isActive ? 1 : 0
                        border.color: themeBridge.border

                        Row {
                            id: modeContent
                            anchors.centerIn: parent
                            spacing: 5

                            AppIcon {
                                name: modelData.icon
                                size: 15
                                color: modeBtn.isActive ? themeBridge.accentStart : themeBridge.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                visible: !root.compactMode
                                text: modelData.label
                                font.pixelSize: 12
                                font.weight: modeBtn.isActive ? Font.DemiBold : Font.Normal
                                color: modeBtn.isActive ? themeBridge.textPrimary : themeBridge.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        MouseArea {
                            id: modeMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.viewModeSelected(modelData.key)
                        }

                        ToolTip.visible: modeMouse.containsMouse && root.compactMode
                        ToolTip.text: modelData.label
                        ToolTip.delay: 300
                    }
                }
            }
        }

        // Odak Modu (Bölünmüş görünümde listeyi gizle/göster)
        AppButton {
            visible: root.viewMode === "split"
            variant: root.listCollapsed ? "primary" : "secondary"
            iconName: "panel-left"
            implicitWidth: 36
            implicitHeight: 36
            Layout.preferredWidth: 36
            Layout.alignment: Qt.AlignVCenter
            onClicked: root.toggleListRequested()

            ToolTip.visible: hovered
            ToolTip.text: root.listCollapsed
                ? i18nBridge.tr("projects_focus_show_list", "Listeyi Göster")
                : i18nBridge.tr("projects_focus_hide_list", "Listeyi Gizle")
            ToolTip.delay: 300
        }

        // Birincil CTA: Yeni Proje
        AppButton {
            id: newProjectBtn
            variant: "primary"
            iconName: "plus"
            text: root.compactMode ? "" : i18nBridge.tr("projects_new_btn", "Yeni Proje")
            implicitHeight: 36
            Layout.preferredWidth: root.compactMode ? 36 : newProjectBtn.implicitWidth
            Layout.alignment: Qt.AlignVCenter
            onClicked: root.createProjectRequested()

            ToolTip.visible: hovered && root.compactMode
            ToolTip.text: i18nBridge.tr("projects_new_btn", "Yeni Proje")
            ToolTip.delay: 300
        }
    }

    // Satır 2: Durum Filtre Hapları (sayaçlı, Engellendi dahil) ve Sıralama Seçici
    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.spacing.md

        Flickable {
            Layout.fillWidth: true
            Layout.preferredHeight: 32
            contentWidth: filterRow.implicitWidth
            boundsBehavior: Flickable.StopAtBounds
            clip: true

            Row {
                id: filterRow
                height: parent.height
                spacing: 6

                Repeater {
                    model: [
                        { "key": "ALL", "label": i18nBridge.tr("filter_all", "Tümü") },
                        { "key": "ACTIVE", "label": i18nBridge.tr("status_active", "Aktif") },
                        { "key": "PLANNED", "label": i18nBridge.tr("status_planned", "Planlandı") },
                        { "key": "ON_HOLD", "label": i18nBridge.tr("status_on_hold", "Beklemede") },
                        { "key": "BLOCKED", "label": i18nBridge.tr("status_blocked", "Engellendi") },
                        { "key": "COMPLETED", "label": i18nBridge.tr("status_completed", "Tamamlandı") }
                    ]

                    Rectangle {
                        id: pill
                        readonly property bool isActive: root.activeStatusFilter === modelData.key
                        readonly property int pillCount: root.statusCounts[modelData.key] !== undefined ? root.statusCounts[modelData.key] : 0
                        visible: isActive || modelData.key === "ALL" || pillCount > 0
                        width: pillInner.implicitWidth + 20
                        height: 28
                        radius: 14
                        anchors.verticalCenter: parent.verticalCenter
                        color: isActive ? themeBridge.accentStart : (pillMouse.containsMouse ? themeBridge.surfaceAlt : "transparent")
                        border.width: 1
                        border.color: isActive ? themeBridge.accentStart : (pillMouse.containsMouse ? themeBridge.border : "transparent")

                        Behavior on color { ColorAnimation { duration: Theme.animation.fast } }

                        Row {
                            id: pillInner
                            anchors.centerIn: parent
                            spacing: 6

                            Text {
                                text: modelData.label
                                font.pixelSize: Theme.typography.sizeSmall
                                font.weight: pill.isActive ? Font.DemiBold : Font.Medium
                                color: pill.isActive ? themeBridge.iconOnAccent : themeBridge.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: String(pill.pillCount)
                                font.pixelSize: 10
                                font.weight: Font.DemiBold
                                color: pill.isActive ? themeBridge.iconOnAccent : themeBridge.textMuted
                                opacity: pill.isActive ? 0.9 : 0.85
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        MouseArea {
                            id: pillMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.statusFilterSelected(modelData.key)
                        }
                    }
                }
            }
        }

        AppComboBox {
            id: sortCombo
            Layout.fillWidth: false
            Layout.preferredWidth: 165
            model: [
                { "text": i18nBridge.tr("projects_sort_default", "Varsayılan Sıra"), "value": "default" },
                { "text": i18nBridge.tr("projects_sort_priority", "Öncelik"), "value": "priority" },
                { "text": i18nBridge.tr("projects_sort_progress", "İlerleme"), "value": "progress_desc" },
                { "text": i18nBridge.tr("projects_sort_title", "Ada Göre"), "value": "title_asc" }
            ]
            onValueSelected: function(val) {
                root.sortSelected(String(val));
            }
        }
    }
}
