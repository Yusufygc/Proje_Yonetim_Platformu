import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Öncelik dağılımı kartı: Biten veya Açık görevler arasında geçiş yapılabilir.
AppCard {
    id: root
    height: 220

    property string mode: "completed" // "completed" | "open"

    Column {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            width: parent.width
            spacing: 8

            Text {
                text: i18nBridge.tr("analytics_panel_priority_title", "Öncelik Dağılımı")
                font.pixelSize: 14
                font.weight: Font.DemiBold
                color: themeBridge.textPrimary
                Layout.fillWidth: true
                elide: Text.ElideRight
            }

            Rectangle {
                height: 24
                width: toggleRow.implicitWidth + 4
                radius: 6
                color: themeBridge.background
                border.width: 1
                border.color: themeBridge.border

                Row {
                    id: toggleRow
                    anchors.centerIn: parent
                    spacing: 2

                    Repeater {
                        model: [
                            { key: "completed", label: i18nBridge.tr("analytics_priority_completed", "Biten") },
                            { key: "open", label: i18nBridge.tr("analytics_priority_open", "Açık") }
                        ]

                        Rectangle {
                            height: 18
                            width: modeText.implicitWidth + 12
                            radius: 4
                            color: root.mode === modelData.key ? themeBridge.surfaceRaised : "transparent"

                            Text {
                                id: modeText
                                anchors.centerIn: parent
                                text: modelData.label
                                font.pixelSize: 10
                                font.weight: root.mode === modelData.key ? Font.DemiBold : Font.Normal
                                color: root.mode === modelData.key ? themeBridge.textPrimary : themeBridge.textSecondary
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.mode = modelData.key
                            }
                        }
                    }
                }
            }
        }

        Repeater {
            model: analyticsViewModel.priorityDistribution

            Column {
                width: parent.width
                spacing: 4

                readonly property int itemCount: root.mode === "open" ? (modelData.openValue || 0) : (modelData.value || 0)
                readonly property int totalCount: root.mode === "open"
                    ? (analyticsViewModel.kpis.openTotal || 0)
                    : (analyticsViewModel.kpis.totalCompleted || 0)

                Row {
                    width: parent.width
                    spacing: 8

                    Rectangle {
                        width: 10
                        height: 10
                        radius: 5
                        color: modelData.color
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: modelData.label
                        font.pixelSize: 12
                        font.weight: Font.Medium
                        color: themeBridge.textPrimary
                        width: parent.width - 120
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: itemCount + " " + i18nBridge.tr("analytics_tasks_unit", "görev")
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                        color: themeBridge.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Rectangle {
                    width: parent.width
                    height: 6
                    radius: 3
                    color: themeBridge.background

                    Rectangle {
                        width: totalCount > 0 ? (parent.width * (itemCount / totalCount)) : 0
                        height: parent.height
                        radius: 3
                        color: modelData.color

                        Behavior on width {
                            NumberAnimation { duration: 200; easing.type: Easing.OutQuad }
                        }
                    }
                }
            }
        }
    }
}
