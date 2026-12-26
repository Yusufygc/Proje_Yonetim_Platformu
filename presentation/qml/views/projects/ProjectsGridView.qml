import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"

// Projeler sayfası kart ızgara (grid) görünümü.
Item {
    id: root

    property bool hasActiveFilter: false
    signal openProjectRequested(int projectId)
    signal clearFiltersRequested()
    signal createProjectRequested()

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
            default: return pt || "";
        }
    }

    ScrollView {
        id: gridScroll
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true
        visible: projectViewModel && projectViewModel.model && projectViewModel.model.count > 0

        ScrollBar.vertical: AppScrollBar { }

        Grid {
            id: gridLayout
            readonly property int spacingVal: Theme.spacing.lg
            readonly property int cols: Math.max(1, Math.min(3, Math.floor((gridScroll.availableWidth - 14 + spacingVal) / 310)))
            readonly property real cardWidth: Math.floor((gridScroll.availableWidth - 14 - (cols - 1) * spacingVal) / cols)

            width: gridScroll.availableWidth - 14
            columns: cols
            spacing: spacingVal
            property int hoveredProjectId: -1

            onVisibleChanged: {
                if (!visible) hoveredProjectId = -1;
            }

            Repeater {
                model: projectViewModel ? projectViewModel.model : null

                AppCard {
                    id: gridCard
                    width: gridLayout.cardWidth
                    height: 176
                    hoverable: false
                    padding: Theme.spacing.lg

                    readonly property bool isSelected: Boolean(projectViewModel && projectViewModel.selectedProjectId === model.projectId)
                    readonly property bool isCardHovered: gridLayout.hoveredProjectId === model.projectId

                    color: isCardHovered
                        ? (themeBridge.isDark ? themeBridge.surfaceRaised : themeBridge.surfaceAlt)
                        : themeBridge.surface
                    border.width: isSelected ? 1.5 : 1
                    border.color: (isSelected || isCardHovered) ? themeBridge.accentStart : themeBridge.border

                    HoverHandler {
                        onHoveredChanged: {
                            if (hovered) {
                                gridLayout.hoveredProjectId = model.projectId;
                            } else if (gridLayout.hoveredProjectId === model.projectId) {
                                gridLayout.hoveredProjectId = -1;
                            }
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        hoverEnabled: false
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            projectViewModel.selectProject(model.projectId);
                            root.openProjectRequested(model.projectId);
                        }
                    }

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: Theme.spacing.sm

                        // Başlık ve Öncelik
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Theme.spacing.sm

                            Text {
                                text: model.title || ""
                                font.pixelSize: Theme.typography.sizeH3
                                font.weight: Theme.typography.weightSemiBold
                                color: gridCard.isSelected ? themeBridge.accentStart : themeBridge.textPrimary
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                maximumLineCount: 2
                                elide: Text.ElideRight
                            }

                            AppBadge {
                                text: root._priorityLabel(model.priority)
                                variant: root._priorityVariant(model.priority)
                                size: "sm"
                                Layout.alignment: Qt.AlignTop
                            }
                        }

                        // Açıklama
                        Text {
                            text: model.description || i18nBridge.tr("summary_empty_meta", "Henüz belirtilmedi")
                            font.pixelSize: 12
                            color: model.description ? themeBridge.textSecondary : themeBridge.textMuted
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                        }

                        Item { Layout.fillHeight: true }

                        // Meta rozetleri
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Theme.spacing.sm

                            StatusIndicator {
                                status: model.status || "PLANNED"
                                Layout.alignment: Qt.AlignVCenter
                            }

                            AppBadge {
                                visible: (model.health || "") !== ""
                                text: root._healthLabel(model.health)
                                variant: root._healthVariant(model.health)
                                showDot: true
                                size: "sm"
                                Layout.alignment: Qt.AlignVCenter
                            }

                            Item { Layout.fillWidth: true }

                            AppBadge {
                                visible: (model.projectType || "") !== ""
                                text: root._typeLabel(model.projectType)
                                variant: "neutral"
                                size: "sm"
                                Layout.alignment: Qt.AlignVCenter
                            }
                        }

                        // İlerleme çubuğu
                        AppProgressBar {
                            Layout.fillWidth: true
                            value: model.progress || 0
                            showLabel: true
                            barHeight: 5
                        }
                    }
                }
            }
        }
    }

    // Boş Durum
    ColumnLayout {
        anchors.centerIn: parent
        spacing: Theme.spacing.md
        visible: !projectViewModel || !projectViewModel.model || projectViewModel.model.count === 0

        AppIcon {
            name: "folder"
            size: 44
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

        AppButton {
            visible: !root.hasActiveFilter
            text: i18nBridge.tr("projects_new_btn", "Yeni Proje")
            iconName: "plus"
            variant: "primary"
            Layout.alignment: Qt.AlignHCenter
            onClicked: root.createProjectRequested()
        }
    }
}
