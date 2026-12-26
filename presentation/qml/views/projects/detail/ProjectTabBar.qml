import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Sayaçlı ve yatay kaydırılabilir proje detay sekme çubuğu.
Rectangle {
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

    height: 40
    radius: Theme.radius.medium
    color: themeBridge.surfaceAlt
    border.width: 1
    border.color: themeBridge.border
    clip: true

    Flickable {
        id: tabFlick
        anchors.fill: parent
        anchors.leftMargin: 4
        anchors.rightMargin: 4
        contentWidth: tabRow.implicitWidth
        contentHeight: height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Row {
            id: tabRow
            x: tabFlick.width > implicitWidth ? Math.floor((tabFlick.width - implicitWidth) / 2) : 0
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4

            Repeater {
                model: root.tabsModel

                Rectangle {
                    id: tabBtn
                    readonly property bool isActive: root.currentTab === index
                    width: tabContent.implicitWidth + 22
                    height: 30
                    radius: 6
                    color: isActive
                        ? themeBridge.surfaceRaised
                        : (tabMouse.containsMouse ? themeBridge.hoverOverlay : "transparent")
                    border.width: isActive ? 1 : 0
                    border.color: themeBridge.border

                    Behavior on color { ColorAnimation { duration: Theme.animation.fast } }

                    Row {
                        id: tabContent
                        anchors.centerIn: parent
                        spacing: 6

                        Text {
                            text: modelData.label
                            font.pixelSize: 12
                            font.weight: tabBtn.isActive ? Font.DemiBold : Font.Normal
                            color: tabBtn.isActive ? themeBridge.accentStart : themeBridge.textSecondary
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Rectangle {
                            visible: modelData.count > 0
                            width: Math.max(18, countTxt.implicitWidth + 8)
                            height: 16
                            radius: 8
                            color: tabBtn.isActive
                                ? Theme.accentAlpha(themeBridge.currentTheme, themeBridge.isDark ? 0.25 : 0.14)
                                : themeBridge.surface
                            anchors.verticalCenter: parent.verticalCenter

                            Text {
                                id: countTxt
                                anchors.centerIn: parent
                                text: String(modelData.count)
                                font.pixelSize: 10
                                font.weight: Font.DemiBold
                                color: tabBtn.isActive ? themeBridge.accentStart : themeBridge.textMuted
                            }
                        }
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
