import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Açılan/Tamamlanan akış ve yalnızca Tamamlanan çubuk grafiğini tek kartta sekmeli sunar.
AppCard {
    id: root
    objectName: "trendChart"
    height: 290

    property string mode: "flow" // "flow" | "completed"
    // Tamamlanan grafiği ilk seçildiğinde oluşturulur.
    property bool completedVisited: false
    onModeChanged: if (mode === "completed") completedVisited = true

    Column {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            width: parent.width
            spacing: 12

            Text {
                text: root.mode === "flow"
                    ? i18nBridge.tr("analytics_panel_flow_title", "Açılan ve Tamamlanan Görevler")
                    : i18nBridge.tr("analytics_panel_time_title", "Zaman İçinde Tamamlanan Görevler")
                font.pixelSize: 14
                font.weight: Font.DemiBold
                color: themeBridge.textPrimary
                Layout.fillWidth: true
                elide: Text.ElideRight
            }

            // Lejant ve Net Fark (yalnızca Akış sekmesinde)
            Row {
                visible: root.mode === "flow"
                spacing: 12

                Repeater {
                    model: [
                        { label: i18nBridge.tr("analytics_flow_created", "Açılan"), color: themeBridge.accentStart },
                        { label: i18nBridge.tr("analytics_flow_completed", "Tamamlanan"), color: themeBridge.success }
                    ]

                    Row {
                        spacing: 5
                        anchors.verticalCenter: parent.verticalCenter
                        Rectangle { width: 8; height: 8; radius: 4; color: modelData.color; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: modelData.label; font.pixelSize: 11; color: themeBridge.textSecondary }
                    }
                }

                Text {
                    text: i18nBridge.tr("analytics_flow_gain", "Net Fark") + ": " + (flowChart.netGain > 0 ? "+" : "") + flowChart.netGain
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    color: flowChart.netGain < 0 ? themeBridge.warning : themeBridge.success
                    anchors.verticalCenter: parent.verticalCenter

                    MouseArea {
                        id: netGainHover
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.NoButton

                        ToolTip.visible: containsMouse
                        ToolTip.delay: 200
                        ToolTip.text: i18nBridge.tr("analytics_flow_completed", "Tamamlanan") + ": " + flowChart.totalCompleted
                                    + "  ·  "
                                    + i18nBridge.tr("analytics_flow_created", "Açılan") + ": " + flowChart.totalCreated
                    }
                }
            }

            // Kompakt sekme anahtarı
            Rectangle {
                height: 28
                width: tabRow.implicitWidth + 6
                radius: 7
                color: themeBridge.background
                border.width: 1
                border.color: themeBridge.border

                Row {
                    id: tabRow
                    anchors.centerIn: parent
                    spacing: 2

                    Repeater {
                        model: [
                            { key: "flow", label: i18nBridge.tr("analytics_tab_flow", "Akış (Açılan / Biten)") },
                            { key: "completed", label: i18nBridge.tr("analytics_tab_completed", "Tamamlanan") }
                        ]

                        Rectangle {
                            height: 22
                            width: tabText.implicitWidth + 16
                            radius: 5
                            color: root.mode === modelData.key ? themeBridge.surfaceRaised : "transparent"

                            Text {
                                id: tabText
                                anchors.centerIn: parent
                                text: modelData.label
                                font.pixelSize: 11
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

        Item {
            width: parent.width
            height: Math.max(0, parent.height - 40)

            FlowChart {
                id: flowChart
                anchors.fill: parent
                visible: root.mode === "flow"
            }

            Loader {
                objectName: "completedChartLoader"
                anchors.fill: parent
                active: root.completedVisited
                visible: root.mode === "completed"
                sourceComponent: Component { TimeSeriesChart { } }
            }
        }
    }
}
