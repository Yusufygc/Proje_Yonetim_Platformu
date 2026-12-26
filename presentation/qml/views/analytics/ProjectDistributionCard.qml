import QtQuick 2.15
import QtQuick.Controls 2.15
import "../../components"

// Proje dağılımı kartı: tüm projeleri kaydırılabilir gösterir; tıklayınca o projeye filtreler.
AppCard {
    id: root
    height: 220

    readonly property int maxProjectCount: {
        var maxP = 1
        var pDist = analyticsViewModel.projectDistribution
        for (var j = 0; j < pDist.length; j++) {
            if (pDist[j].count > maxP) maxP = pDist[j].count
        }
        return maxP
    }

    Column {
        anchors.fill: parent
        spacing: 10

        Text {
            text: i18nBridge.tr("analytics_panel_project_title", "Proje Dağılımı")
            font.pixelSize: 14
            font.weight: Font.DemiBold
            color: themeBridge.textPrimary
        }

        Text {
            text: i18nBridge.tr("analytics_no_project_dist", "Tamamlanan proje görevi bulunmuyor.")
            font.pixelSize: 12
            color: themeBridge.textMuted
            visible: analyticsViewModel.projectDistribution.length === 0
        }

        ScrollView {
            id: projScroll
            width: parent.width
            height: Math.max(0, parent.height - 32)
            contentWidth: availableWidth
            clip: true
            visible: analyticsViewModel.projectDistribution.length > 0

            ScrollBar.vertical: AppScrollBar { }

            Column {
                width: projScroll.availableWidth - 8
                spacing: 6

                Repeater {
                    model: analyticsViewModel.projectDistribution

                    Rectangle {
                        readonly property bool isActiveProject: modelData.id > 0 && analyticsViewModel.projectId === modelData.id
                        width: parent.width
                        height: 32
                        radius: 6
                        color: {
                            if (isActiveProject) return themeBridge.isDark ? Qt.rgba(0.39, 0.4, 0.95, 0.18) : Qt.rgba(0.39, 0.4, 0.95, 0.10)
                            if (projMouse.containsMouse && modelData.id > 0) return themeBridge.hoverOverlay
                            return "transparent"
                        }

                        Column {
                            anchors.fill: parent
                            anchors.leftMargin: 6
                            anchors.rightMargin: 6
                            anchors.topMargin: 3
                            spacing: 4

                            Row {
                                width: parent.width
                                spacing: 8

                                Text {
                                    text: modelData.title
                                    font.pixelSize: 12
                                    font.weight: isActiveProject ? Font.DemiBold : Font.Medium
                                    color: isActiveProject ? themeBridge.accentStart : themeBridge.textPrimary
                                    elide: Text.ElideRight
                                    width: parent.width - 90
                                }

                                Text {
                                    text: modelData.count + " " + i18nBridge.tr("analytics_tasks_unit", "görev")
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                    color: themeBridge.accentStart
                                }
                            }

                            Rectangle {
                                width: parent.width
                                height: 6
                                radius: 3
                                color: themeBridge.background

                                Rectangle {
                                    width: parent.width * (modelData.count / root.maxProjectCount)
                                    height: parent.height
                                    radius: 3
                                    color: themeBridge.accentStart
                                }
                            }
                        }

                        MouseArea {
                            id: projMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: modelData.id > 0 ? Qt.PointingHandCursor : Qt.ArrowCursor
                            onClicked: {
                                if (modelData.id <= 0) return
                                if (analyticsViewModel.projectId === modelData.id) {
                                    analyticsViewModel.setProjectId(0)
                                } else {
                                    analyticsViewModel.setProjectId(modelData.id)
                                }
                            }
                        }

                        ToolTip.visible: projMouse.containsMouse && modelData.id > 0
                        ToolTip.delay: 250
                        ToolTip.text: isActiveProject
                            ? i18nBridge.tr("analytics_project_clear_tip", "Proje filtresini kaldır")
                            : i18nBridge.tr("analytics_project_filter_tip", "Bu projeye filtrele")
                    }
                }
            }
        }
    }
}
