import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"

Rectangle {
    id: root

    property int projectId: 0
    property string title: ""
    property string projectType: ""
    property string status: "PLANNED"
    property string priority: "MEDIUM"
    property int progress: 0
    property bool isSelected: false
    property bool isHovered: false

    signal clicked()
    signal hoverChanged(bool hovered)

    width: parent ? parent.width : 260
    height: 76
    radius: Theme.radius.medium

    color: {
        if (root.isSelected) return Theme.accentAlpha(themeBridge.currentTheme, themeBridge.isDark ? 0.20 : 0.10);
        if (root.isHovered) return themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt;
        return themeBridge.surface;
    }

    border.width: root.isSelected ? 1.5 : 1
    border.color: root.isSelected ? themeBridge.accentStart : (root.isHovered ? themeBridge.border : "transparent")

    HoverHandler {
        onHoveredChanged: root.hoverChanged(hovered)
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: false
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        anchors.topMargin: 10
        anchors.bottomMargin: 10
        spacing: 8

        // Üst Satır: Başlık ve Öncelik Rozeti
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Text {
                id: projTitleText
                Layout.fillWidth: true
                text: root.title
                font.pixelSize: Theme.typography.sizeBody
                font.weight: Theme.typography.weightSemiBold
                color: root.isSelected ? themeBridge.accentStart : themeBridge.textPrimary
                elide: Text.ElideRight
                Layout.alignment: Qt.AlignVCenter

                ToolTip.visible: titleHoverArea.containsMouse && projTitleText.truncated
                ToolTip.text: root.title
                ToolTip.delay: 400

                MouseArea {
                    id: titleHoverArea
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton
                }
            }

            AppBadge {
                id: priorityBadge
                visible: root.priority !== ""
                size: "sm"
                text: {
                    switch (root.priority) {
                        case "CRITICAL": return i18nBridge.tr("priority_critical", "Kritik");
                        case "HIGH": return i18nBridge.tr("priority_high", "Yüksek");
                        case "LOW": return i18nBridge.tr("priority_low", "Düşük");
                        default: return i18nBridge.tr("priority_medium", "Orta");
                    }
                }
                variant: {
                    switch (root.priority) {
                        case "CRITICAL": return "danger";
                        case "HIGH": return "warning";
                        case "LOW": return "neutral";
                        default: return "accent";
                    }
                }
                Layout.alignment: Qt.AlignVCenter
            }
        }

        // Alt Satır: Durum Göstergesi ve İlerleme Çubuğu
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            StatusIndicator {
                status: root.status
                Layout.alignment: Qt.AlignVCenter
            }

            Item { Layout.fillWidth: true }

            AppProgressBar {
                value: root.progress
                showLabel: true
                barHeight: 4
                implicitWidth: 84
                Layout.alignment: Qt.AlignVCenter
            }
        }
    }
}
