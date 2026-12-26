import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Tek değerli ölçüt kartı; genişliği kullanan yer belirler.
AppCard {
    id: root

    property string label: ""
    property string value: ""
    property string description: ""
    property color valueColor: themeBridge.accentStart
    property int valueSize: 24
    property string deltaText: ""
    property color deltaColor: themeBridge.textMuted

    height: 108

    Column {
        anchors.centerIn: parent
        width: parent.width
        spacing: 3

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.label
            font.pixelSize: 12
            color: themeBridge.textSecondary
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.value
            font.pixelSize: root.valueSize
            font.weight: Font.Bold
            color: root.valueColor
            elide: Text.ElideRight
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 6

            Text {
                text: root.description
                font.pixelSize: 11
                color: themeBridge.textMuted
                anchors.verticalCenter: parent.verticalCenter
            }

            Rectangle {
                visible: root.deltaText !== ""
                height: 18
                radius: 9
                width: deltaLabel.implicitWidth + 10
                color: Qt.rgba(root.deltaColor.r, root.deltaColor.g, root.deltaColor.b, 0.16)
                anchors.verticalCenter: parent.verticalCenter

                Text {
                    id: deltaLabel
                    anchors.centerIn: parent
                    text: root.deltaText
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    color: root.deltaColor
                }

                MouseArea {
                    id: deltaHover
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton

                    ToolTip.visible: containsMouse
                    ToolTip.delay: 200
                    ToolTip.text: i18nBridge.tr("analytics_delta_prev", "önceki döneme göre")
                }
            }
        }
    }
}
