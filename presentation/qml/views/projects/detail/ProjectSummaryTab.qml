import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Sade ve ferah proje brifingi (Özet sekmesi).
ScrollView {
    id: root

    property var project: ({})
    signal openTasksRequested()

    readonly property var summary: projectViewModel && projectViewModel.selectedTaskSummary
        ? projectViewModel.selectedTaskSummary
        : ({ "total": 0, "done": 0, "in_progress": 0, "blocked": 0, "todo": 0 })
    readonly property bool hasLongDescription: (root.project.description || "").length > 120
    readonly property bool hasProblem: (root.project.problem_statement || "").trim() !== ""
    readonly property bool hasAudience: (root.project.target_audience || "").trim() !== ""
    readonly property bool hasSchedule: (root.project.start_date || "") !== "" || (root.project.target_date || "") !== ""
    readonly property bool hasLinks: (root.project.github_repo || "") !== "" || (root.project.local_path || "") !== ""
    readonly property bool hasLeftContent: hasLongDescription || hasProblem || hasAudience
    readonly property bool hasMissingDetails: !hasProblem || !hasAudience || !hasSchedule

    contentWidth: availableWidth
    clip: true

    ScrollBar.vertical: AppScrollBar { }

    GridLayout {
        width: Math.max(0, root.availableWidth - (root.contentHeight > root.height ? 12 : 0))
        columns: (root.hasLeftContent && width >= 540) ? 2 : 1
        columnSpacing: Theme.spacing.xl
        rowSpacing: Theme.spacing.lg

        // Sol Sütun: Yalnızca dolu olan kapsam alanları gösterilir
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.alignment: Qt.AlignTop
            spacing: Theme.spacing.lg
            visible: root.hasLeftContent

            // Uzun açıklama (kısası başlık altında zaten görünüyor)
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: root.hasLongDescription

                Text {
                    text: i18nBridge.tr("section_description", "AÇIKLAMA")
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: themeBridge.textMuted
                }

                Text {
                    Layout.fillWidth: true
                    text: root.project.description || ""
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textPrimary
                    wrapMode: Text.WordWrap
                    lineHeight: 1.4
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: themeBridge.border
                opacity: 0.6
                visible: root.hasLongDescription && (root.hasProblem || root.hasAudience)
            }

            // Problem Tanımı
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: root.hasProblem

                Text {
                    text: i18nBridge.tr("summary_problem_label", "Problem Tanımı").toUpperCase()
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: themeBridge.textMuted
                }

                Text {
                    Layout.fillWidth: true
                    text: root.project.problem_statement || ""
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                    wrapMode: Text.WordWrap
                    lineHeight: 1.4
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: themeBridge.border
                opacity: 0.6
                visible: root.hasProblem && root.hasAudience
            }

            // Hedef Kitle
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: root.hasAudience

                Text {
                    text: i18nBridge.tr("summary_audience_label", "Hedef Kitle").toUpperCase()
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: themeBridge.textMuted
                }

                Text {
                    Layout.fillWidth: true
                    text: root.project.target_audience || ""
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                    wrapMode: Text.WordWrap
                    lineHeight: 1.4
                }
            }
        }

        // Sağ Sütun: Görev Özeti, Takvim, Hızlı Bağlantılar ve Eksik Bilgi Ekleme
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.alignment: Qt.AlignTop
            spacing: Theme.spacing.lg

            // Görev Özeti Kartı (ferah surfaceAlt ayrımı)
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: breakdownCol.implicitHeight + 32
                radius: Theme.radius.medium
                color: themeBridge.surfaceAlt
                border.width: 1
                border.color: themeBridge.border

                ColumnLayout {
                    id: breakdownCol
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: i18nBridge.tr("summary_tasks_breakdown", "Görev Durumu").toUpperCase()
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            color: themeBridge.textMuted
                            Layout.fillWidth: true
                        }

                        AppButton {
                            variant: "ghost"
                            text: i18nBridge.tr("tab_tasks", "Görevler")
                            iconName: "arrow-right"
                            iconSize: 13
                            implicitHeight: 26
                            onClicked: root.openTasksRequested()
                        }
                    }

                    // Segmentli ilerleme çubuğu
                    Rectangle {
                        Layout.fillWidth: true
                        height: 8
                        radius: 4
                        color: themeBridge.surface
                        clip: true

                        Row {
                            anchors.fill: parent
                            readonly property real total: Math.max(1, root.summary.total || 0)

                            Rectangle {
                                height: parent.height
                                width: parent.width * ((root.summary.done || 0) / parent.total)
                                color: themeBridge.success
                            }
                            Rectangle {
                                height: parent.height
                                width: parent.width * ((root.summary.in_progress || 0) / parent.total)
                                color: themeBridge.accentStart
                            }
                            Rectangle {
                                height: parent.height
                                width: parent.width * ((root.summary.blocked || 0) / parent.total)
                                color: themeBridge.danger
                            }
                        }
                    }

                    // Sayısal dağılım satırı (4 eşit sütun)
                    Row {
                        Layout.fillWidth: true
                        spacing: 8

                        readonly property real colWidth: Math.max(40, (width - 24) / 4)

                        Column {
                            width: parent.colWidth
                            spacing: 2
                            Text { text: String(root.summary.done || 0); font.pixelSize: 16; font.weight: Font.Bold; color: themeBridge.success }
                            Text { text: i18nBridge.tr("status_completed", "Tamamlandı"); font.pixelSize: 10; color: themeBridge.textMuted; elide: Text.ElideRight; width: parent.width }
                        }
                        Column {
                            width: parent.colWidth
                            spacing: 2
                            Text { text: String(root.summary.in_progress || 0); font.pixelSize: 16; font.weight: Font.Bold; color: themeBridge.accentStart }
                            Text { text: i18nBridge.tr("status_in_progress", "Sürüyor"); font.pixelSize: 10; color: themeBridge.textMuted; elide: Text.ElideRight; width: parent.width }
                        }
                        Column {
                            width: parent.colWidth
                            spacing: 2
                            Text { text: String(root.summary.blocked || 0); font.pixelSize: 16; font.weight: Font.Bold; color: themeBridge.danger }
                            Text { text: i18nBridge.tr("status_blocked", "Engellendi"); font.pixelSize: 10; color: themeBridge.textMuted; elide: Text.ElideRight; width: parent.width }
                        }
                        Column {
                            width: parent.colWidth
                            spacing: 2
                            Text { text: String(root.summary.todo || 0); font.pixelSize: 16; font.weight: Font.Bold; color: themeBridge.textPrimary }
                            Text { text: i18nBridge.tr("status_todo", "Yapılacak"); font.pixelSize: 10; color: themeBridge.textMuted; elide: Text.ElideRight; width: parent.width }
                        }
                    }
                }
            }

            // Takvim Bilgisi (yalnızca doluysa)
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: root.hasSchedule

                Text {
                    text: i18nBridge.tr("summary_schedule_label", "Takvim").toUpperCase()
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: themeBridge.textMuted
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Column {
                        spacing: 2
                        visible: (root.project.start_date || "") !== ""
                        Text { text: i18nBridge.tr("summary_start_date", "Başlangıç"); font.pixelSize: 11; color: themeBridge.textMuted }
                        Text { text: root.project.start_date || ""; font.pixelSize: 13; font.weight: Font.Medium; color: themeBridge.textPrimary }
                    }

                    Column {
                        spacing: 2
                        visible: (root.project.target_date || "") !== ""
                        Text { text: i18nBridge.tr("summary_target_date", "Hedef / Bitiş"); font.pixelSize: 11; color: themeBridge.textMuted }
                        Text { text: root.project.target_date || ""; font.pixelSize: 13; font.weight: Font.Medium; color: themeBridge.textPrimary }
                    }
                }
            }

            // Hızlı Bağlantılar
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 8
                visible: root.hasLinks

                Text {
                    text: i18nBridge.tr("summary_links_label", "Hızlı Bağlantılar").toUpperCase()
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: themeBridge.textMuted
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 8

                    AppButton {
                        visible: (root.project.github_repo || "") !== ""
                        variant: "secondary"
                        text: i18nBridge.tr("summary_github_repo", "GitHub Deposu")
                        iconName: "external-link"
                        iconSize: 14
                        implicitHeight: 32
                        onClicked: projectSubitemsViewModel.openUrlOrPath(root.project.github_repo)
                    }

                    AppButton {
                        visible: (root.project.local_path || "") !== ""
                        variant: "secondary"
                        text: i18nBridge.tr("summary_local_folder", "Yerel Klasör")
                        iconName: "folder"
                        iconSize: 14
                        implicitHeight: 32
                        onClicked: projectSubitemsViewModel.openUrlOrPath(root.project.local_path)
                    }
                }
            }

            // Boş alanlar için tek satır sakin çağrı
            AppButton {
                visible: root.hasMissingDetails
                variant: "ghost"
                iconName: "pencil"
                iconSize: 13
                text: i18nBridge.tr("summary_add_details_cta", "Problem tanımı, hedef kitle veya takvim ekle")
                implicitHeight: 30
                Layout.alignment: Qt.AlignLeft
                onClicked: projectViewModel.openEditDialog(root.project.id)
            }
        }
    }
}
