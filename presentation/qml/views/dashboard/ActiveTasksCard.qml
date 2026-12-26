import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Tüm projelerde "Devam Ediyor" durumundaki görevler; sol kutudan tek tıkla tamamlanır.
AppCard {
    id: root
    implicitHeight: contentCol.implicitHeight + 2 * padding

    readonly property var tasks: dashboardViewModel ? dashboardViewModel.inProgressTasks : []

    ColumnLayout {
        id: contentCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Text {
                text: i18nBridge.tr("dashboard_in_progress_title", "Şu An Üzerinde Çalıştıklarım")
                font.pixelSize: 14
                font.weight: Font.DemiBold
                color: themeBridge.textPrimary
                Layout.fillWidth: true
            }

            AppBadge {
                visible: root.tasks.length > 0
                text: root.tasks.length.toString()
                variant: "info"
                size: "sm"
            }

            AppIcon {
                name: "square-check"
                size: 16
                color: themeBridge.accentStart
            }
        }

        Column {
            Layout.fillWidth: true
            spacing: 4
            visible: root.tasks.length > 0

            Repeater {
                model: root.tasks.slice(0, 6)

                Rectangle {
                    width: parent.width
                    height: 36
                    radius: 6
                    color: activeRowMouse.containsMouse ? themeBridge.hoverOverlay : "transparent"

                    MouseArea {
                        id: activeRowMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (modelData.project_id) {
                                taskViewModel.selectProject(modelData.project_id)
                            }
                            if (modelData.id) {
                                taskViewModel.selectTask(modelData.id)
                            }
                            navBridge.navigateTo("tasks")
                        }
                    }

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 6
                        anchors.rightMargin: 6
                        spacing: 10

                        // Tek tıkla tamamla kutusu
                        Rectangle {
                            width: 18
                            height: 18
                            radius: 4
                            color: completeMouse.containsMouse ? Qt.rgba(0.06, 0.73, 0.51, 0.18) : "transparent"
                            border.width: 1.5
                            border.color: completeMouse.containsMouse ? themeBridge.success : themeBridge.accentStart
                            Layout.alignment: Qt.AlignVCenter

                            AppIcon {
                                anchors.centerIn: parent
                                name: "check"
                                size: 11
                                color: themeBridge.success
                                visible: completeMouse.containsMouse
                            }

                            MouseArea {
                                id: completeMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    if (taskViewModel && modelData.id) {
                                        taskViewModel.toggleTaskStatus(modelData.id)
                                    }
                                }
                            }

                            ToolTip.visible: completeMouse.containsMouse
                            ToolTip.delay: 200
                            ToolTip.text: i18nBridge.tr("dashboard_complete_task_tip", "Tamamlandı olarak işaretle")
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
                            Layout.maximumWidth: 160
                            elide: Text.ElideRight
                            Layout.alignment: Qt.AlignVCenter
                        }

                        AppBadge {
                            text: {
                                if (modelData.priority === "CRITICAL") return i18nBridge.tr("priority_critical", "Kritik")
                                if (modelData.priority === "HIGH") return i18nBridge.tr("priority_high", "Yüksek")
                                if (modelData.priority === "LOW") return i18nBridge.tr("priority_low", "Düşük")
                                return i18nBridge.tr("priority_medium", "Orta")
                            }
                            variant: {
                                if (modelData.priority === "CRITICAL") return "danger"
                                if (modelData.priority === "HIGH") return "warning"
                                if (modelData.priority === "LOW") return "neutral"
                                return "info"
                            }
                            size: "sm"
                            Layout.alignment: Qt.AlignVCenter
                        }
                    }
                }
            }
        }

        Text {
            visible: root.tasks.length === 0
            text: i18nBridge.tr("dashboard_no_in_progress", "Devam eden görev bulunmuyor.")
            font.pixelSize: 12
            color: themeBridge.textMuted
            Layout.fillWidth: true
            topPadding: 4
            bottomPadding: 4
        }
    }
}
