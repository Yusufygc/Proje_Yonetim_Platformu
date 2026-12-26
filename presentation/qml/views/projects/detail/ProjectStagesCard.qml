import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Yatay etkileşimli süreç şeridi (Pipeline Stepper).
// Varsayılan olarak kompakt tek şerit halinde durur; tüm aşamalar bitmişse tek satırlık özete daralır.
Item {
    id: root
    implicitHeight: mainCol.implicitHeight

    property bool detailsOpen: false
    property bool stripExpanded: false
    property int inspectedIndex: -1

    readonly property var stages: projectViewModel && projectViewModel.selectedStages ? projectViewModel.selectedStages : []
    readonly property int doneCount: {
        var count = 0;
        for (var i = 0; i < stages.length; i++) {
            if (_isDone(stages[i].status)) count++;
        }
        return count;
    }
    readonly property bool allCompleted: stages.length > 0 && doneCount === stages.length
    readonly property int activeIndex: {
        for (var i = 0; i < stages.length; i++) {
            if (_isActive(stages[i].status)) return i;
        }
        return -1;
    }
    readonly property int firstPendingIndex: {
        for (var i = 0; i < stages.length; i++) {
            if (stages[i].status === "NOT_STARTED") return i;
        }
        return -1;
    }
    readonly property var activeStage: activeIndex >= 0 ? stages[activeIndex] : null
    readonly property var nextPendingStage: firstPendingIndex >= 0 ? stages[firstPendingIndex] : null
    readonly property var inspectedStage: {
        if (inspectedIndex >= 0 && inspectedIndex < stages.length) return stages[inspectedIndex];
        if (activeIndex >= 0) return stages[activeIndex];
        if (firstPendingIndex >= 0) return stages[firstPendingIndex];
        return stages.length > 0 ? stages[0] : null;
    }
    readonly property int resolvedInspectedIndex: {
        if (inspectedIndex >= 0 && inspectedIndex < stages.length) return inspectedIndex;
        if (activeIndex >= 0) return activeIndex;
        if (firstPendingIndex >= 0) return firstPendingIndex;
        return 0;
    }

    function _isDone(st) {
        return st === "DONE" || st === "COMPLETED" || st === "SKIPPED";
    }

    function _isActive(st) {
        return st === "ACTIVE" || st === "IN_PROGRESS";
    }

    function _statusLabel(st) {
        if (st === "DONE" || st === "COMPLETED") return i18nBridge.tr("status_completed", "Tamamlandı");
        if (st === "ACTIVE" || st === "IN_PROGRESS") return i18nBridge.tr("status_active", "Aktif");
        if (st === "SKIPPED") return i18nBridge.tr("status_skipped", "Atlandı");
        return i18nBridge.tr("status_not_started", "Başlamadı");
    }

    function _statusVariant(st) {
        if (st === "DONE" || st === "COMPLETED") return "success";
        if (st === "ACTIVE" || st === "IN_PROGRESS") return "accent";
        return "neutral";
    }

    Connections {
        target: projectViewModel
        function onSelectedProjectChanged() {
            root.inspectedIndex = -1;
            root.detailsOpen = false;
            root.stripExpanded = false;
        }
    }

    ColumnLayout {
        id: mainCol
        width: parent.width
        spacing: 10

        // Üst satır: özet bilgisi + yalnızca geçerli tek birincil aksiyon + detay aç/kapat
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Text {
                text: i18nBridge.tr("section_stages", "SÜREÇ AŞAMALARI")
                font.pixelSize: 11
                font.weight: Font.Bold
                color: themeBridge.textMuted
                Layout.alignment: Qt.AlignVCenter
            }

            Text {
                text: root.doneCount + "/" + root.stages.length
                font.pixelSize: 11
                font.weight: Font.DemiBold
                color: themeBridge.textSecondary
                Layout.alignment: Qt.AlignVCenter
            }

            AppBadge {
                visible: root.activeStage !== null
                text: root.activeStage ? (root.activeStage.name || "") : ""
                variant: "accent"
                showDot: true
                size: "sm"
                Layout.alignment: Qt.AlignVCenter
            }

            AppBadge {
                visible: root.allCompleted
                text: i18nBridge.tr("stage_all_completed", "Tüm aşamalar tamamlandı")
                variant: "success"
                showDot: true
                size: "sm"
                Layout.alignment: Qt.AlignVCenter
            }

            Item { Layout.fillWidth: true }

            // Yalnızca aktif aşama varken "Tamamla", yoksa ilk bekleyen aşama için "Aktif Et"
            AppButton {
                visible: root.activeStage !== null
                variant: "primary"
                iconName: "arrow-right"
                iconSize: 14
                text: i18nBridge.tr("stage_complete_active", "Tamamla")
                implicitHeight: 28
                onClicked: {
                    if (root.activeStage) projectViewModel.completeStage(root.activeStage.id);
                }
                Layout.alignment: Qt.AlignVCenter

                ToolTip.visible: hovered && root.activeStage !== null
                ToolTip.text: root.activeStage ? (root.activeStage.name + " — " + i18nBridge.tr("stage_next_hint", "Sıradaki aşamaya geç")) : ""
                ToolTip.delay: 300
            }

            AppButton {
                visible: root.activeStage === null && root.nextPendingStage !== null
                variant: "primary"
                iconName: "arrow-right"
                iconSize: 14
                text: i18nBridge.tr("btn_activate_stage", "Aktif Et")
                implicitHeight: 28
                onClicked: {
                    if (root.nextPendingStage) projectViewModel.activateStage(root.nextPendingStage.id);
                }
                Layout.alignment: Qt.AlignVCenter
            }

            AppButton {
                visible: root.allCompleted
                variant: "ghost"
                iconName: root.stripExpanded ? "chevron-up" : "chevron-down"
                iconSize: 14
                text: root.stripExpanded
                    ? i18nBridge.tr("stage_hide_strip", "Aşamaları Gizle")
                    : i18nBridge.tr("stage_show_strip", "Aşamaları Göster")
                implicitHeight: 28
                onClicked: {
                    root.stripExpanded = !root.stripExpanded;
                    if (!root.stripExpanded) root.detailsOpen = false;
                }
                Layout.alignment: Qt.AlignVCenter
            }

            AppButton {
                visible: !root.allCompleted && root.stages.length > 0
                variant: "ghost"
                iconName: root.detailsOpen ? "chevron-up" : "chevron-down"
                iconSize: 14
                text: i18nBridge.tr("stage_details_toggle", "Detay")
                implicitHeight: 28
                onClicked: root.detailsOpen = !root.detailsOpen
                Layout.alignment: Qt.AlignVCenter
            }
        }

        // Yatay Pipeline Stepper Şeridi
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 42
            spacing: 0
            visible: root.stages.length > 0 && (!root.allCompleted || root.stripExpanded)

            Repeater {
                model: root.stages

                Item {
                    id: stepItem
                    Layout.fillWidth: true
                    Layout.preferredHeight: 42

                    readonly property bool isDone: root._isDone(modelData.status)
                    readonly property bool isActive: root._isActive(modelData.status)
                    readonly property bool isInspected: root.detailsOpen && root.resolvedInspectedIndex === index
                    readonly property bool prevDone: index > 0 && root._isDone(root.stages[index - 1].status)

                    // Sol bağlantı çizgisi
                    Rectangle {
                        visible: index > 0
                        anchors.left: parent.left
                        anchors.right: nodeCircle.left
                        anchors.verticalCenter: nodeCircle.verticalCenter
                        height: 2
                        color: stepItem.prevDone ? themeBridge.success : themeBridge.border
                    }

                    // Sağ bağlantı çizgisi
                    Rectangle {
                        visible: index < root.stages.length - 1
                        anchors.left: nodeCircle.right
                        anchors.right: parent.right
                        anchors.verticalCenter: nodeCircle.verticalCenter
                        height: 2
                        color: stepItem.isDone ? themeBridge.success : themeBridge.border
                    }

                    // Aktif / incelenen vurgu halkası
                    Rectangle {
                        visible: stepItem.isActive || stepItem.isInspected
                        width: 28
                        height: 28
                        radius: 14
                        anchors.centerIn: nodeCircle
                        color: Theme.accentAlpha(themeBridge.currentTheme, stepItem.isActive ? 0.22 : 0.14)
                    }

                    // Adım Dairesi
                    Rectangle {
                        id: nodeCircle
                        width: 20
                        height: 20
                        radius: 10
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.top: parent.top
                        anchors.topMargin: 2
                        color: {
                            if (stepItem.isDone) return themeBridge.success;
                            if (stepItem.isActive) return themeBridge.accentStart;
                            return themeBridge.surfaceAlt;
                        }
                        border.width: (stepItem.isDone || stepItem.isActive) ? 0 : 1.5
                        border.color: stepItem.isInspected ? themeBridge.accentStart : themeBridge.border

                        AppIcon {
                            visible: stepItem.isDone
                            anchors.centerIn: parent
                            name: "check"
                            size: 12
                            color: "#FFFFFF"
                        }

                        Text {
                            visible: !stepItem.isDone
                            anchors.centerIn: parent
                            text: String(index + 1)
                            font.pixelSize: 10
                            font.weight: stepItem.isActive ? Font.Bold : Font.Medium
                            color: stepItem.isActive ? themeBridge.iconOnAccent : themeBridge.textSecondary
                        }
                    }

                    // Aşama Adı (düğüm altında, kırpılmadan okunur)
                    Text {
                        anchors.top: nodeCircle.bottom
                        anchors.topMargin: 5
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.leftMargin: 2
                        anchors.rightMargin: 2
                        text: modelData.name || ""
                        font.pixelSize: 10
                        font.weight: stepItem.isActive || stepItem.isInspected ? Font.DemiBold : Font.Normal
                        color: {
                            if (stepItem.isActive) return themeBridge.accentStart;
                            if (stepItem.isInspected) return themeBridge.textPrimary;
                            if (stepItem.isDone) return themeBridge.textSecondary;
                            return themeBridge.textMuted;
                        }
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                    }

                    MouseArea {
                        id: stepMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (root.detailsOpen && root.resolvedInspectedIndex === index) {
                                root.detailsOpen = false;
                            } else {
                                root.inspectedIndex = index;
                                root.detailsOpen = true;
                            }
                        }
                    }

                    ToolTip.visible: stepMouse.containsMouse
                    ToolTip.text: (index + 1) + ". " + (modelData.name || "") + " (" + root._statusLabel(modelData.status) + ")"
                    ToolTip.delay: 300
                }
            }
        }

        // Seçilen Aşama İnceleme Şeridi (yalnızca Detay açıkken görünür)
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: inspectorRow.implicitHeight + 14
            radius: Theme.radius.medium
            color: themeBridge.surfaceAlt
            border.width: 1
            border.color: themeBridge.border
            visible: root.detailsOpen && root.inspectedStage !== null && (!root.allCompleted || root.stripExpanded)

            RowLayout {
                id: inspectorRow
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 10

                Text {
                    text: root.inspectedStage ? ((root.resolvedInspectedIndex + 1) + ". " + (root.inspectedStage.name || "")) : ""
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                    color: themeBridge.textPrimary
                    Layout.alignment: Qt.AlignVCenter
                }

                AppBadge {
                    text: root.inspectedStage ? root._statusLabel(root.inspectedStage.status) : ""
                    variant: root.inspectedStage ? root._statusVariant(root.inspectedStage.status) : "neutral"
                    size: "sm"
                    Layout.alignment: Qt.AlignVCenter
                }

                Item { Layout.fillWidth: true }

                // Yalnızca iş kuralının izin verdiği aksiyon gösterilir
                AppButton {
                    visible: root.inspectedStage !== null && root._isActive(root.inspectedStage.status)
                    variant: "secondary"
                    iconName: "check"
                    iconSize: 13
                    text: i18nBridge.tr("btn_complete_stage", "Tamamla")
                    implicitHeight: 28
                    onClicked: {
                        if (root.inspectedStage) projectViewModel.completeStage(root.inspectedStage.id);
                    }
                    Layout.alignment: Qt.AlignVCenter
                }

                AppButton {
                    visible: root.inspectedStage !== null
                        && root.inspectedStage.status === "NOT_STARTED"
                        && root.activeStage === null
                    variant: "secondary"
                    iconName: "arrow-right"
                    iconSize: 13
                    text: i18nBridge.tr("btn_activate_stage", "Aktif Et")
                    implicitHeight: 28
                    onClicked: {
                        if (root.inspectedStage) projectViewModel.activateStage(root.inspectedStage.id);
                    }
                    Layout.alignment: Qt.AlignVCenter
                }
            }
        }
    }
}
