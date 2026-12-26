import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Sade alt çizgili ve sayaçlı proje detay sekme çubuğu.
Item {
    id: root

    property int currentTab: 0
    signal tabSelected(int index)

    readonly property var tabsModel: [
        { "label": i18nBridge.tr("tab_summary", "Özet"), "count": 0 },
        { "label": i18nBridge.tr("tab_tasks", "Görevler"), "count": projectViewModel && projectViewModel.selectedTasks ? projectViewModel.selectedTasks.length : 0 },
        { "label": i18nBridge.tr("tab_decisions", "Kararlar"), "count": projectSubitemsViewModel && projectSubitemsViewModel.selectedDecisions ? projectSubitemsViewModel.selectedDecisions.length : 0 },
        { "label": i18nBridge.tr("tab_notes", "Notlar"), "count": projectSubitemsViewModel && projectSubitemsViewModel.selectedNotes ? projectSubitemsViewModel.selectedNotes.length : 0 },
        { "label": i18nBridge.tr("tab_resources", "Kaynaklar"), "count": projectSubitemsViewModel && projectSubitemsViewModel.selectedResources ? projectSubitemsViewModel.selectedResources.length : 0 },
        { "label": i18nBridge.tr("tab_outputs", "Çıktılar"), "count": projectSubitemsViewModel && projectSubitemsViewModel.selectedOutputs ? projectSubitemsViewModel.selectedOutputs.length : 0 },
        { "label": i18nBridge.tr("tab_activity", "Geçmiş"), "count": projectSubitemsViewModel && projectSubitemsViewModel.selectedActivity ? projectSubitemsViewModel.selectedActivity.length : 0 }
    ]

    height: 36
    clip: true

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: themeBridge.border
    }

    Flickable {
        id: tabFlick
        anchors.fill: parent
        contentWidth: tabRow.implicitWidth
        contentHeight: height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Row {
            id: tabRow
            x: 0
            height: tabFlick.height
            spacing: 4

            Repeater {
                model: root.tabsModel

                Item {
                    id: tabBtn
                    readonly property bool isActive: root.currentTab === index
                    width: tabContent.implicitWidth + 20
                    height: 36

                    Rectangle {
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.topMargin: 2
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 4
                        radius: 6
                        color: (!tabBtn.isActive && tabMouse.containsMouse) ? themeBridge.hoverOverlay : "transparent"

                        Behavior on color { ColorAnimation { duration: Theme.animation.fast } }
                    }

                    Row {
                        id: tabContent
                        anchors.centerIn: parent
                        anchors.verticalCenterOffset: -1
                        spacing: 5

                        Text {
                            text: modelData.label
                            font.pixelSize: 12
                            font.weight: tabBtn.isActive ? Font.DemiBold : Font.Normal
                            color: tabBtn.isActive ? themeBridge.accentStart : (tabMouse.containsMouse ? themeBridge.textPrimary : themeBridge.textSecondary)
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            visible: modelData.count > 0
                            text: String(modelData.count)
                            font.pixelSize: 11
                            font.weight: tabBtn.isActive ? Font.DemiBold : Font.Normal
                            color: tabBtn.isActive ? themeBridge.accentStart : themeBridge.textMuted
                            opacity: tabBtn.isActive ? 0.9 : 0.7
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Rectangle {
                        visible: tabBtn.isActive
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.leftMargin: 6
                        anchors.rightMargin: 6
                        anchors.bottom: parent.bottom
                        height: 2
                        radius: 1
                        color: themeBridge.accentStart
                    }

                    MouseArea {
                        id: tabMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.tabSelected(index)
                    }
                }
            }
        }
    }
}
