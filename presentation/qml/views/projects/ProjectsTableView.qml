import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"

// Projeler sayfası tablo (liste) görünümü. Başlık ve satır sütun genişlikleri birebir eşleşir.
AppCard {
    id: root

    property bool hasActiveFilter: false
    signal openProjectRequested(int projectId)
    signal editProjectRequested(int projectId)
    signal clearFiltersRequested()
    signal createProjectRequested()

    padding: Theme.spacing.md

    function _priorityLabel(priority) {
        switch (priority) {
            case "CRITICAL": return i18nBridge.tr("priority_critical", "Kritik");
            case "HIGH": return i18nBridge.tr("priority_high", "Yüksek");
            case "LOW": return i18nBridge.tr("priority_low", "Düşük");
            default: return i18nBridge.tr("priority_medium", "Orta");
        }
    }

    function _priorityVariant(priority) {
        switch (priority) {
            case "CRITICAL": return "danger";
            case "HIGH": return "warning";
            case "LOW": return "neutral";
            default: return "accent";
        }
    }

    function _healthLabel(health) {
        switch (health) {
            case "GOOD": return i18nBridge.tr("health_good", "Yolunda");
            case "AT_RISK": return i18nBridge.tr("health_at_risk", "Riskli");
            case "BLOCKED": return i18nBridge.tr("health_blocked", "Tıkandı");
            default: return i18nBridge.tr("health_unknown", "Belirsiz");
        }
    }

    function _healthVariant(health) {
        switch (health) {
            case "GOOD": return "success";
            case "AT_RISK": return "warning";
            case "BLOCKED": return "danger";
            default: return "neutral";
        }
    }

    function _typeLabel(pt) {
        var key = (pt || "").toUpperCase();
        switch (key) {
            case "SOFTWARE": case "YAZILIM": return i18nBridge.tr("project_type_software", "Yazılım");
            case "EDUCATION": case "EGITIM": case "EĞİTİM": return i18nBridge.tr("project_type_education", "Eğitim");
            case "RESEARCH": case "ARASTIRMA": case "ARAŞTIRMA": return i18nBridge.tr("project_type_research", "Araştırma");
            case "DESIGN": case "TASARIM": return i18nBridge.tr("project_type_design", "Tasarım");
            case "INTERNAL": case "IC ARAC": case "İÇ ARAÇ": return i18nBridge.tr("project_type_internal", "İç araç");
            case "CLIENT": case "MUSTERI": case "MÜŞTERİ İŞİ": return i18nBridge.tr("project_type_client", "Müşteri işi");
            case "EXPERIMENTAL": case "DENEYSEL": return i18nBridge.tr("project_type_experimental", "Deneysel");
            case "WEB": return "Web";
            case "MOBILE": return "Mobil";
            case "DESKTOP": return "Masaüstü";
            case "CLI": return "CLI";
            case "OTHER": case "DIGER": case "DİĞER": return i18nBridge.tr("project_type_other", "Diğer");
            default: return pt || "—";
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spacing.sm

        // Tablo Başlık Satırı
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 12
            Layout.rightMargin: 26 // kaydırma çubuğu payı
            Layout.preferredHeight: 30
            spacing: 10

            Text {
                text: i18nBridge.tr("col_project", "Proje")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.fillWidth: true
            }

            Text {
                text: i18nBridge.tr("col_type", "Tür")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.preferredWidth: 96
            }

            Text {
                text: i18nBridge.tr("col_status", "Durum")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.preferredWidth: 112
            }

            Text {
                text: i18nBridge.tr("col_priority", "Öncelik")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.preferredWidth: 84
            }

            Text {
                text: i18nBridge.tr("col_health", "Sağlık")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.preferredWidth: 90
            }

            Text {
                text: i18nBridge.tr("col_progress", "İlerleme")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                Layout.preferredWidth: 124
            }

            Text {
                text: i18nBridge.tr("col_actions", "İşlem")
                font.pixelSize: Theme.typography.sizeSmall
                font.weight: Theme.typography.weightSemiBold
                color: themeBridge.textMuted
                horizontalAlignment: Text.AlignRight
                Layout.preferredWidth: 70
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: themeBridge.border
        }

        // Tablo Satırları
        ListView {
            id: tableList
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: projectViewModel ? projectViewModel.model : null

            property int hoveredProjectId: -1

            onVisibleChanged: {
                if (!visible) hoveredProjectId = -1;
            }

            Connections {
                target: projectViewModel ? projectViewModel.model : null
                function onModelReset() { tableList.hoveredProjectId = -1; }
            }

            ScrollBar.vertical: AppScrollBar { }

            delegate: Rectangle {
                id: rowItem
                width: tableList.width - 14
                height: 56
                readonly property bool isRowSelected: Boolean(projectViewModel && projectViewModel.selectedProjectId === model.projectId)
                readonly property bool isRowHovered: tableList.hoveredProjectId === model.projectId

                color: {
                    if (isRowSelected) {
                        return Theme.accentAlpha(
                            themeBridge.currentTheme,
                            themeBridge.isDark ? (isRowHovered ? 0.22 : 0.14) : (isRowHovered ? 0.14 : 0.08)
                        );
                    }
                    if (isRowHovered) {
                        return themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt;
                    }
                    return "transparent";
                }
                radius: Theme.radius.small

                HoverHandler {
                    id: rowHover
                    onHoveredChanged: {
                        if (hovered) {
                            tableList.hoveredProjectId = model.projectId;
                        } else if (tableList.hoveredProjectId === model.projectId) {
                            tableList.hoveredProjectId = -1;
                        }
                    }
                }

                MouseArea {
                    id: rowMouse
                    anchors.fill: parent
                    hoverEnabled: false
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        projectViewModel.selectProject(model.projectId);
                        root.openProjectRequested(model.projectId);
                    }
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 12
                    anchors.rightMargin: 12
                    spacing: 10

                    // Proje başlık + kısa açıklama
                    Column {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignVCenter
                        spacing: 2

                        Text {
                            width: parent.width
                            text: model.title || ""
                            font.pixelSize: Theme.typography.sizeBody
                            font.weight: Theme.typography.weightSemiBold
                            color: themeBridge.textPrimary
                            elide: Text.ElideRight
                        }

                        Text {
                            width: parent.width
                            visible: (model.description || "") !== ""
                            text: model.description || ""
                            font.pixelSize: 11
                            color: themeBridge.textMuted
                            elide: Text.ElideRight
                        }
                    }

                    Text {
                        text: root._typeLabel(model.projectType)
                        font.pixelSize: 12
                        color: themeBridge.textSecondary
                        elide: Text.ElideRight
                        Layout.preferredWidth: 96
                        Layout.alignment: Qt.AlignVCenter
                    }

                    Item {
                        Layout.preferredWidth: 112
                        Layout.fillHeight: true

                        StatusIndicator {
                            status: model.status || "PLANNED"
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Item {
                        Layout.preferredWidth: 84
                        Layout.fillHeight: true

                        AppBadge {
                            text: root._priorityLabel(model.priority)
                            variant: root._priorityVariant(model.priority)
                            size: "sm"
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Item {
                        Layout.preferredWidth: 90
                        Layout.fillHeight: true

                        AppBadge {
                            visible: (model.health || "") !== ""
                            text: root._healthLabel(model.health)
                            variant: root._healthVariant(model.health)
                            showDot: true
                            size: "sm"
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    AppProgressBar {
                        value: model.progress || 0
                        showLabel: true
                        barHeight: 5
                        Layout.preferredWidth: 124
                        Layout.alignment: Qt.AlignVCenter
                    }

                    Row {
                        Layout.preferredWidth: 70
                        Layout.alignment: Qt.AlignVCenter
                        spacing: 6
                        layoutDirection: Qt.RightToLeft

                        AppButton {
                            iconName: "arrow-right"
                            iconSize: 14
                            variant: "ghost"
                            implicitWidth: 28
                            implicitHeight: 28
                            onClicked: {
                                projectViewModel.selectProject(model.projectId);
                                root.openProjectRequested(model.projectId);
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: i18nBridge.tr("tab_summary", "Özet")
                            ToolTip.delay: 300
                        }

                        AppButton {
                            iconName: "pencil"
                            iconSize: 14
                            variant: "ghost"
                            implicitWidth: 28
                            implicitHeight: 28
                            onClicked: root.editProjectRequested(model.projectId)
                            ToolTip.visible: hovered
                            ToolTip.text: i18nBridge.tr("action_edit", "Düzenle")
                            ToolTip.delay: 300
                        }
                    }
                }

                Rectangle {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    height: 1
                    color: themeBridge.border
                    opacity: 0.55
                }
            }

            // Boş Durum
            ColumnLayout {
                anchors.centerIn: parent
                spacing: Theme.spacing.md
                visible: tableList.count === 0

                AppIcon {
                    name: "folder"
                    size: 40
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignHCenter
                }

                Text {
                    text: root.hasActiveFilter
                        ? i18nBridge.tr("projects_no_match", "Filtreyle eşleşen proje bulunamadı.")
                        : i18nBridge.tr("projects_empty", "Henüz proje yok.\nYeni oluşturmak için\n+'ya basın.")
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                    Layout.alignment: Qt.AlignHCenter
                }

                AppButton {
                    visible: root.hasActiveFilter
                    text: i18nBridge.tr("projects_clear_filters", "Filtreleri Temizle")
                    variant: "secondary"
                    Layout.alignment: Qt.AlignHCenter
                    onClicked: root.clearFiltersRequested()
                }
            }
        }
    }
}
