import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"
import "../../theme"

Rectangle {
    id: root

    width: ListView.view ? (ListView.view.width - 14) : 280
    height: 104
    radius: Theme.radius.medium
    clip: true

    readonly property var ownerList: ListView.view
    property bool isSelected: memoViewModel ? memoViewModel.selectedMemoId === model.memoId : false
    property bool isHovered: ownerList ? (ownerList.hoveredMemoId === model.memoId) : cardHover.hovered

    signal deleteRequested(int memoId, string memoTitle)

    function getCleanSummary(raw) {
        if (!raw) return i18nBridge.tr("memo_empty_body", "Boş not...");
        var s = ("" + raw).replace(/<[^>]*>/g, " ")
                          .replace(/[#*_`~>-]/g, " ")
                          .replace(/[\r\n]+/g, " ")
                          .replace(/\s+/g, " ")
                          .trim();
        return s.length > 0 ? s : i18nBridge.tr("memo_empty_body", "Boş not...");
    }

    // Not kategorisi için zarif renk noktası (zemin temayla uyumlu kalır)
    readonly property var accentDots: ["#EAB308", "#22C55E", "#0EA5E9", "#EC4899", "#8B5CF6"]
    readonly property color dotColor: accentDots[Math.abs(model.memoId || 0) % 5]

    color: {
        if (isSelected) return Theme.accentAlpha(themeBridge.currentTheme, themeBridge.isDark ? 0.18 : 0.10);
        if (isHovered) return themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt;
        return themeBridge.surface;
    }

    border.color: isSelected ? Theme.accent(themeBridge.currentTheme) : themeBridge.border
    border.width: isSelected ? 1.5 : 1

    HoverHandler {
        id: cardHover
        onHoveredChanged: {
            if (!root.ownerList) return;
            if (hovered) {
                root.ownerList.hoveredMemoId = model.memoId;
            } else if (root.ownerList.hoveredMemoId === model.memoId) {
                root.ownerList.hoveredMemoId = -1;
            }
        }
    }

    MouseArea {
        id: cardMouseArea
        anchors.fill: parent
        hoverEnabled: false
        cursorShape: Qt.PointingHandCursor
        onClicked: {
            if (memoViewModel) memoViewModel.selectMemo(model.memoId)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        spacing: 4

        // Başlık, renk noktası ve Eylemler
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spacing.sm

            Rectangle {
                width: 8
                height: 8
                radius: 4
                color: root.dotColor
                Layout.alignment: Qt.AlignVCenter
            }

            Text {
                text: model.title || i18nBridge.tr("untitled_note", "İsimsiz Not")
                font.pixelSize: Theme.typography.sizeBody
                font.weight: Theme.typography.weightSemiBold
                color: isSelected ? themeBridge.accentStart : themeBridge.textPrimary
                Layout.fillWidth: true
                elide: Text.ElideRight
            }

            AppIcon {
                name: "pen-tool"
                size: 14
                color: Theme.accent(themeBridge.currentTheme)
                visible: model.drawingData && model.drawingData.length > 5
            }

            AppButton {
                iconName: "trash-2"
                iconSize: 13
                btnVariant: "ghost"
                implicitWidth: 26
                implicitHeight: 26
                opacity: isHovered ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.animation.fast } }
                onClicked: {
                    root.deleteRequested(model.memoId, model.title || i18nBridge.tr("untitled_note", "İsimsiz Not"))
                }

                ToolTip.visible: hovered && isHovered
                ToolTip.text: i18nBridge.tr("action_delete", "Sil")
                ToolTip.delay: 350
            }
        }

        // Metin Özeti
        Text {
            text: root.getCleanSummary(model.body)
            font.pixelSize: Theme.typography.sizeSmall
            color: themeBridge.textSecondary
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            elide: Text.ElideRight
            maximumLineCount: 2
        }

        Item { Layout.fillHeight: true }

        // Tarih
        Text {
            text: model.updatedAt || ""
            font.pixelSize: 11
            color: themeBridge.textMuted
            Layout.fillWidth: true
        }
    }
}
