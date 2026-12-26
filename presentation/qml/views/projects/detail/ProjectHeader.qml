import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Kompakt proje başlığı, eylem menüsü, meta rozetler ve sağa hizalı ilerleme çubuğu.
ColumnLayout {
    id: root

    property var project: ({})
    signal deleteRequested(int projectId, string projectTitle)

    spacing: 8

    // Satır 1: Başlık + Düzenle + Taşma Menüsü (Arşivle / Sil)
    RowLayout {
        Layout.fillWidth: true
        spacing: 12

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2

            Text {
                Layout.fillWidth: true
                text: root.project.title || ""
                font.pixelSize: Theme.typography.sizeH1 - 2
                font.weight: Theme.typography.weightBold
                color: themeBridge.textPrimary
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            Text {
                Layout.fillWidth: true
                visible: (root.project.description || "") !== ""
                text: root.project.description || ""
                font.pixelSize: 12
                color: themeBridge.textSecondary
                elide: Text.ElideRight
                maximumLineCount: 1
            }
        }

        RowLayout {
            spacing: 6
            Layout.alignment: Qt.AlignTop

            AppButton {
                variant: "secondary"
                text: i18nBridge.tr("action_edit", "Düzenle")
                iconName: "pencil"
                iconSize: 14
                implicitHeight: 32
                onClicked: projectViewModel.openEditDialog(root.project.id)
            }

            AppButton {
                id: overflowBtn
                variant: "secondary"
                iconName: "more-horizontal"
                iconSize: 16
                implicitWidth: 32
                implicitHeight: 32
                onClicked: actionMenu.open()

                ToolTip.visible: hovered && !actionMenu.opened
                ToolTip.text: i18nBridge.tr("action_more", "Diğer işlemler")
                ToolTip.delay: 300

                Menu {
                    id: actionMenu
                    y: overflowBtn.height + 4
                    x: overflowBtn.width - width
                    padding: 4
                    implicitWidth: 168

                    background: Rectangle {
                        radius: Theme.radius.medium
                        color: themeBridge.surface
                        border.width: 1
                        border.color: themeBridge.border
                    }

                    MenuItem {
                        id: archiveItem
                        height: 34
                        contentItem: Row {
                            spacing: 8
                            AppIcon {
                                name: "archive"
                                size: 14
                                color: archiveItem.hovered ? themeBridge.accentStart : themeBridge.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: root.project.is_archived
                                    ? i18nBridge.tr("action_restore", "Geri Yükle")
                                    : i18nBridge.tr("action_archive", "Arşivle")
                                font.pixelSize: 12
                                color: archiveItem.hovered ? themeBridge.accentStart : themeBridge.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                        background: Rectangle {
                            radius: 6
                            color: archiveItem.hovered ? themeBridge.hoverOverlay : "transparent"
                        }
                        onTriggered: {
                            if (root.project.is_archived) {
                                projectViewModel.restoreProject(root.project.id);
                            } else {
                                projectViewModel.archiveProject(root.project.id);
                            }
                        }
                    }

                    MenuSeparator {
                        contentItem: Rectangle {
                            implicitHeight: 1
                            color: themeBridge.border
                        }
                    }

                    MenuItem {
                        id: deleteItem
                        height: 34
                        contentItem: Row {
                            spacing: 8
                            AppIcon {
                                name: "trash"
                                size: 14
                                color: themeBridge.danger
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: i18nBridge.tr("action_delete", "Sil")
                                font.pixelSize: 12
                                font.weight: Font.Medium
                                color: themeBridge.danger
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                        background: Rectangle {
                            radius: 6
                            color: {
                                if (!deleteItem.hovered) return "transparent";
                                var c = Qt.color(themeBridge.danger);
                                return Qt.rgba(c.r, c.g, c.b, themeBridge.isDark ? 0.2 : 0.1);
                            }
                        }
                        onTriggered: root.deleteRequested(root.project.id, root.project.title || "")
                    }
                }
            }
        }
    }

    // Satır 2: Meta rozetleri ve sağa yaslı ilerleme çubuğu
    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        StatusIndicator {
            status: root.project.status || "PLANNED"
            Layout.alignment: Qt.AlignVCenter
        }

        AppBadge {
            text: {
                switch (root.project.priority) {
                    case "CRITICAL": return i18nBridge.tr("priority_critical", "Kritik");
                    case "HIGH": return i18nBridge.tr("priority_high", "Yüksek");
                    case "LOW": return i18nBridge.tr("priority_low", "Düşük");
                    default: return i18nBridge.tr("priority_medium", "Orta");
                }
            }
            variant: {
                switch (root.project.priority) {
                    case "CRITICAL": return "danger";
                    case "HIGH": return "warning";
                    case "LOW": return "neutral";
                    default: return "accent";
                }
            }
            showDot: true
            size: "sm"
            Layout.alignment: Qt.AlignVCenter
        }

        AppBadge {
            visible: (root.project.health || "") !== ""
            text: {
                switch (root.project.health) {
                    case "GOOD": return i18nBridge.tr("health_good", "Yolunda");
                    case "AT_RISK": return i18nBridge.tr("health_at_risk", "Riskli");
                    case "BLOCKED": return i18nBridge.tr("health_blocked", "Tıkandı");
                    default: return i18nBridge.tr("health_unknown", "Belirsiz");
                }
            }
            variant: {
                switch (root.project.health) {
                    case "GOOD": return "success";
                    case "AT_RISK": return "warning";
                    case "BLOCKED": return "danger";
                    default: return "neutral";
                }
            }
            showDot: true
            size: "sm"
            Layout.alignment: Qt.AlignVCenter
        }

        AppBadge {
            visible: (root.project.project_type || "") !== ""
            text: {
                var pt = (root.project.project_type || "").toUpperCase();
                switch (pt) {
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
                    default: return root.project.project_type || "";
                }
            }
            variant: "neutral"
            size: "sm"
            Layout.alignment: Qt.AlignVCenter
        }

        Item { Layout.fillWidth: true }

        AppProgressBar {
            value: root.project.progress || 0
            showLabel: true
            barHeight: 6
            implicitWidth: 120
            Layout.alignment: Qt.AlignVCenter
        }
    }
}
