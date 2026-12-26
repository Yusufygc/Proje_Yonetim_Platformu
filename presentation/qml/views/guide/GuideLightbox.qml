import QtQuick 2.15
import QtQuick.Layouts 1.15
import "../../components"

// Ekran görüntüsünü tam pencere büyük gösteren modal önizleme.
Rectangle {
    id: root

    property bool open: false
    property url imageSource: ""
    property string caption: ""

    anchors.fill: parent
    visible: open
    color: Qt.rgba(0, 0, 0, 0.80)
    z: 950

    function show(source, text) {
        imageSource = source
        caption = text
        open = true
    }

    function close() {
        open = false
    }

    Shortcut {
        sequence: "Escape"
        enabled: root.visible && root.open
        onActivated: root.close()
    }

    MouseArea {
        anchors.fill: parent
        onClicked: root.close()
    }

    Rectangle {
        width: Math.min(parent.width - 56, 1320)
        height: Math.min(parent.height - 56, 860)
        anchors.centerIn: parent
        radius: 12
        color: themeBridge.surface
        border.width: 1
        border.color: themeBridge.border

        MouseArea {
            anchors.fill: parent
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                spacing: 12

                Text {
                    Layout.fillWidth: true
                    text: root.caption
                    font.pixelSize: 13
                    font.weight: Font.Medium
                    color: themeBridge.textPrimary
                    elide: Text.ElideRight
                }

                AppButton {
                    text: i18nBridge.tr("guide_close_preview", "Kapat (ESC)")
                    variant: "secondary"
                    implicitHeight: 32
                    onClicked: root.close()
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 8
                color: themeBridge.background
                border.width: 1
                border.color: themeBridge.border
                clip: true

                Image {
                    anchors.fill: parent
                    anchors.margins: 6
                    source: root.imageSource
                    fillMode: Image.PreserveAspectFit
                    asynchronous: false
                    smooth: true
                }
            }
        }
    }
}
