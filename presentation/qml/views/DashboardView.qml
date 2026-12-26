import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"
import "dashboard"

ScrollView {
    id: viewRoot
    anchors.fill: parent
    contentWidth: availableWidth
    clip: true

    ScrollBar.vertical: AppScrollBar { }

    Column {
        width: parent.width
        padding: 24
        spacing: 20

        // ── Sayfa Başlığı ────────────────────────────────────────────────────
        Column {
            width: parent.width - 48
            spacing: 4

            Text {
                text: i18nBridge.tr("nav_dashboard", "Ana Panel")
                font.pixelSize: Theme.typography.sizeH1
                font.weight: Theme.typography.weightBold
                color: themeBridge.textPrimary
            }
            Text {
                text: i18nBridge.tr("dash_welcome_desc", "Projelerinizi, görevlerinizi ve fikirlerinizi merkezi olarak yönetmeye başlayın.")
                font.pixelSize: Theme.typography.sizeBody
                color: themeBridge.textSecondary
            }
        }

        // ── Tıklanabilir KPI Kartları ────────────────────────────────────────
        Grid {
            width: parent.width - 48
            columns: Math.max(1, Math.min(4, Math.floor((width + 16) / 240)))
            spacing: 16

            readonly property real cardWidth: (width - (columns - 1) * spacing) / columns

            Repeater {
                model: [
                    {
                        "label": i18nBridge.tr("dash_active_projects", "Aktif Projeler"),
                        "value": dashboardViewModel.activeProjects.toString(),
                        "icon": "folder",
                        "color": themeBridge.accentStart,
                        "page": "projects"
                    },
                    {
                        "label": i18nBridge.tr("dash_pending_tasks", "Açık Görevler"),
                        "value": dashboardViewModel.openTasks.toString(),
                        "icon": "square-check",
                        "color": themeBridge.warning,
                        "page": "tasks"
                    },
                    {
                        "label": i18nBridge.tr("dash_completed_tasks", "Tamamlanan Görevler"),
                        "value": dashboardViewModel.completedTasks.toString(),
                        "icon": "check_square",
                        "color": themeBridge.success,
                        "page": "tasks"
                    },
                    {
                        "label": i18nBridge.tr("dash_ideas", "Havuzdaki Fikirler"),
                        "value": dashboardViewModel.totalIdeas.toString(),
                        "icon": "lightbulb",
                        "color": themeBridge.accentStart,
                        "page": "ideas"
                    }
                ]

                AppCard {
                    width: parent.cardWidth
                    height: 108
                    hoverable: true

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: navBridge.navigateTo(modelData.page)
                    }

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true

                            Text {
                                text: modelData.label
                                font.pixelSize: Theme.typography.sizeBody
                                color: themeBridge.textSecondary
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }

                            AppIcon {
                                name: modelData.icon
                                size: 18
                                color: modelData.color
                            }
                        }

                        Text {
                            text: modelData.value
                            font.pixelSize: 28
                            font.weight: Font.Bold
                            color: themeBridge.textPrimary
                        }

                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }

        // ── Kompakt Hızlı İşlemler Çubuğu ────────────────────────────────────
        AppCard {
            width: parent.width - 48
            height: 68
            padding: 14

            RowLayout {
                anchors.fill: parent
                spacing: 12

                Text {
                    text: i18nBridge.tr("dash_quick_actions", "Hızlı İşlemler")
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                    color: themeBridge.textPrimary
                    Layout.fillWidth: true
                }

                AppButton {
                    variant: "primary"
                    text: i18nBridge.tr("btn_new_project", "Yeni Proje")
                    iconName: "plus"
                    implicitHeight: 36
                    onClicked: navBridge.createNewProject()
                }
                AppButton {
                    variant: "secondary"
                    text: i18nBridge.tr("nav_ideas", "Fikirler")
                    iconName: "lightbulb"
                    implicitHeight: 36
                    onClicked: navBridge.navigateTo("ideas")
                }
                AppButton {
                    variant: "secondary"
                    text: i18nBridge.tr("nav_tasks", "Görevler")
                    iconName: "square-check"
                    implicitHeight: 36
                    onClicked: navBridge.navigateTo("tasks")
                }
                AppButton {
                    variant: "secondary"
                    text: i18nBridge.tr("nav_memo", "Notlarım")
                    iconName: "note-sticky"
                    implicitHeight: 36
                    onClicked: navBridge.navigateTo("memo")
                }
            }
        }

        // ── Şu An Üzerinde Çalıştıklarım ─────────────────────────────────────
        ActiveTasksCard {
            width: parent.width - 48
        }

        // ── Öncelikli Görevler ve Son Fikirler ───────────────────────────────
        Row {
            width: parent.width - 48
            spacing: 16

            AppCard {
                width: (parent.width - 16) / 2
                height: 304

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: i18nBridge.tr("dashboard_high_priority_title", "Yüksek Öncelikli Açık Görevler")
                            font.pixelSize: 14
                            font.weight: Font.DemiBold
                            color: themeBridge.textPrimary
                            Layout.fillWidth: true
                        }

                        AppIcon {
                            name: "square-check"
                            size: 16
                            color: themeBridge.danger
                        }
                    }

                    Column {
                        Layout.fillWidth: true
                        spacing: 4
                        visible: dashboardViewModel.highPriorityTasks.length > 0

                        Repeater {
                            model: dashboardViewModel.highPriorityTasks.slice(0, 6)

                            Rectangle {
                                width: parent.width
                                height: 36
                                radius: 6
                                color: taskRowMouse.containsMouse ? themeBridge.hoverOverlay : "transparent"

                                MouseArea {
                                    id: taskRowMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (modelData.project_id) {
                                            taskViewModel.selectProject(modelData.project_id);
                                        }
                                        navBridge.navigateTo("tasks");
                                    }
                                }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 6
                                    anchors.rightMargin: 6
                                    spacing: 8

                                    StatusIndicator {
                                        status: modelData.status || "PLANNED"
                                        showLabel: false
                                        Layout.alignment: Qt.AlignVCenter
                                    }

                                    Text {
                                        text: modelData.title || ""
                                        font.pixelSize: 12
                                        font.weight: Font.Medium
                                        color: themeBridge.textPrimary
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                        Layout.alignment: Qt.AlignVCenter
                                    }

                                    Text {
                                        visible: (modelData.project_name || "") !== ""
                                        text: modelData.project_name || ""
                                        font.pixelSize: 11
                                        color: themeBridge.textMuted
                                        Layout.maximumWidth: 140
                                        elide: Text.ElideRight
                                        Layout.alignment: Qt.AlignVCenter
                                    }

                                    AppBadge {
                                        text: modelData.priority === "CRITICAL"
                                            ? i18nBridge.tr("priority_critical", "Kritik")
                                            : i18nBridge.tr("priority_high", "Yüksek")
                                        variant: modelData.priority === "CRITICAL" ? "danger" : "warning"
                                        size: "sm"
                                        Layout.alignment: Qt.AlignVCenter
                                    }
                                }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Column {
                        visible: dashboardViewModel.highPriorityTasks.length === 0
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignCenter
                        spacing: 8

                        AppIcon {
                            name: "check"
                            size: 28
                            color: themeBridge.textMuted
                            anchors.horizontalCenter: parent.horizontalCenter
                        }

                        Text {
                            text: i18nBridge.tr("dashboard_no_high_priority", "Kritik veya yüksek öncelikli görev bulunmuyor.")
                            font.pixelSize: 12
                            color: themeBridge.textMuted
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }

                    Item { Layout.fillHeight: true; visible: dashboardViewModel.highPriorityTasks.length === 0 }
                }
            }

            AppCard {
                width: (parent.width - 16) / 2
                height: 304

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: i18nBridge.tr("dashboard_recent_ideas_title", "Son Eklenen Fikirler")
                            font.pixelSize: 14
                            font.weight: Font.DemiBold
                            color: themeBridge.textPrimary
                            Layout.fillWidth: true
                        }

                        AppIcon {
                            name: "lightbulb"
                            size: 16
                            color: themeBridge.accentStart
                        }
                    }

                    Column {
                        Layout.fillWidth: true
                        spacing: 4
                        visible: dashboardViewModel.recentIdeas.length > 0

                        Repeater {
                            model: dashboardViewModel.recentIdeas.slice(0, 6)

                            Rectangle {
                                width: parent.width
                                height: 36
                                radius: 6
                                color: ideaRowMouse.containsMouse ? themeBridge.hoverOverlay : "transparent"

                                MouseArea {
                                    id: ideaRowMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (modelData.id) {
                                            ideaViewModel.selectIdea(modelData.id);
                                        }
                                        navBridge.navigateTo("ideas");
                                    }
                                }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 6
                                    anchors.rightMargin: 6
                                    spacing: 8

                                    AppIcon {
                                        name: "lightbulb"
                                        size: 14
                                        color: themeBridge.accentStart
                                        Layout.alignment: Qt.AlignVCenter
                                    }

                                    Text {
                                        text: modelData.title || ""
                                        font.pixelSize: 12
                                        font.weight: Font.Medium
                                        color: themeBridge.textPrimary
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                        Layout.alignment: Qt.AlignVCenter
                                    }

                                    Text {
                                        text: modelData.created_at || ""
                                        font.pixelSize: 11
                                        color: themeBridge.textMuted
                                        Layout.alignment: Qt.AlignVCenter
                                    }
                                }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Column {
                        visible: dashboardViewModel.recentIdeas.length === 0
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignCenter
                        spacing: 8

                        AppIcon {
                            name: "lightbulb"
                            size: 28
                            color: themeBridge.textMuted
                            anchors.horizontalCenter: parent.horizontalCenter
                        }

                        Text {
                            text: i18nBridge.tr("dashboard_no_recent_ideas", "Henüz fikir eklenmedi.")
                            font.pixelSize: 12
                            color: themeBridge.textMuted
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }

                    Item { Layout.fillHeight: true; visible: dashboardViewModel.recentIdeas.length === 0 }
                }
            }
        }
    }
}
