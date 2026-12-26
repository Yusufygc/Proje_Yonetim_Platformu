import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Kılavuz ekran görüntüsü kartı; tıklandığında tam boy önizleme sinyali yayar.
AppCard {
    id: root

    property url imageSource: ""
    property string caption: ""
    signal previewRequested(url source, string caption)

    padding: 12
    implicitHeight: contentCol.implicitHeight + 2 * padding

    ColumnLayout {
        id: contentCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        spacing: 10

        Rectangle {
            id: frame
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(460, Math.max(220, Math.round(width * 0.59375)))
            radius: 8
            color: themeBridge.background
            border.width: 1
            border.color: imgMouse.containsMouse ? themeBridge.accentStart : themeBridge.border
            clip: true

            Image {
                anchors.fill: parent
                anchors.margins: 4
                source: root.imageSource
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                // Sabit çözme genişliği: pencere boyutlanırken görsel yeniden çözülmez.
                sourceSize.width: 960
                smooth: true
            }

            Rectangle {
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.margins: 10
                height: 28
                width: zoomRow.implicitWidth + 18
                radius: 14
                color: Qt.rgba(0, 0, 0, 0.72)
                opacity: imgMouse.containsMouse ? 1.0 : 0.78

                Behavior on opacity { NumberAnimation { duration: 150 } }

                Row {
                    id: zoomRow
                    anchors.centerIn: parent
                    spacing: 6

                    AppIcon {
                        name: "search"
                        size: 12
                        color: "#FFFFFF"
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: i18nBridge.tr("guide_zoom_hint", "Büyütmek için tıkla")
                        font.pixelSize: 11
                        font.weight: Font.Medium
                        color: "#FFFFFF"
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            MouseArea {
                id: imgMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.previewRequested(root.imageSource, root.caption)
            }
        }

        Text {
            Layout.fillWidth: true
            text: root.caption
            font.pixelSize: 12
            color: themeBridge.textSecondary
            wrapMode: Text.WordWrap
        }
    }
}
