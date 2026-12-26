import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"
import "../../theme"

AppCard {
    id: root
    padding: Theme.spacing.xl
    clip: true

    property var idea: ideaViewModel ? ideaViewModel.selectedIdea : ({})
    property bool hasIdea: Boolean(idea && idea.id !== undefined && idea.id !== 0)

    signal deleteRequested(int ideaId, string ideaTitle)

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.spacing.lg

        // Fikir Seçili Değilse Boş Durum
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.hasIdea

            ColumnLayout {
                anchors.centerIn: parent
                spacing: Theme.spacing.md

                AppIcon {
                    name: "ideas"
                    size: 48
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignHCenter
                }

                Text {
                    text: i18nBridge.tr("idea_detail_select_prompt", "Detayları görüntülemek için bir fikir seçin")
                    font.pixelSize: Theme.typography.sizeH3
                    color: themeBridge.textSecondary
                    Layout.alignment: Qt.AlignHCenter
                }
            }
        }

        // Fikir Detayları
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.spacing.md
            visible: root.hasIdea

            // Başlık & Rozetler & Eylemler
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spacing.md

                Text {
                    text: root.idea.title || ""
                    font.pixelSize: Theme.typography.sizeH2
                    font.weight: Theme.typography.weightBold
                    color: themeBridge.textPrimary
                    Layout.fillWidth: true
                    Layout.minimumWidth: 120
                    wrapMode: Text.WordWrap
                }

                StatusIndicator {
                    status: root.idea.status || "RAW"
                }

                AppBadge {
                    text: {
                        var p = root.idea.priority || "MEDIUM"
                        if (p === "CRITICAL") return i18nBridge.tr("priority_critical", "Kritik")
                        if (p === "HIGH") return i18nBridge.tr("priority_high", "Yüksek")
                        if (p === "LOW") return i18nBridge.tr("priority_low", "Düşük")
                        return i18nBridge.tr("priority_medium", "Orta")
                    }
                    variant: {
                        var pr = root.idea.priority || "MEDIUM"
                        if (pr === "CRITICAL") return "danger"
                        if (pr === "HIGH") return "warning"
                        if (pr === "LOW") return "neutral"
                        return "info"
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: themeBridge.border
            }

            // İçerik Kaydırma Alanı
            ScrollView {
                id: detailScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: availableWidth
                clip: true

                ScrollBar.vertical: AppScrollBar {
                    id: detailScrollBar
                }

                ColumnLayout {
                    width: Math.max(0, detailScroll.availableWidth - (detailScroll.contentHeight > detailScroll.height ? 12 : 0))
                    spacing: Theme.spacing.lg

                    // Problem
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Theme.spacing.xs
                        visible: Boolean(root.idea && root.idea.problem && root.idea.problem.length > 0)

                        Text {
                            text: i18nBridge.tr("idea_dialog_problem_label", "Çözülen Problem")
                            font.pixelSize: Theme.typography.sizeSmall
                            font.weight: Theme.typography.weightSemiBold
                            color: themeBridge.textSecondary
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: probText.implicitHeight + 24
                            radius: Theme.radius.medium
                            color: themeBridge.surfaceAlt
                            border.color: themeBridge.border
                            border.width: 1

                            Text {
                                id: probText
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 12
                                text: root.idea.problem || ""
                                font.pixelSize: Theme.typography.sizeBody
                                color: themeBridge.textPrimary
                                wrapMode: Text.Wrap
                                lineHeight: 1.4
                            }
                        }
                    }

                    // Çözüm
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Theme.spacing.xs
                        visible: Boolean(root.idea && root.idea.solution && root.idea.solution.length > 0)

                        Text {
                            text: i18nBridge.tr("idea_dialog_solution_label", "Önerilen Çözüm")
                            font.pixelSize: Theme.typography.sizeSmall
                            font.weight: Theme.typography.weightSemiBold
                            color: themeBridge.textSecondary
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: solText.implicitHeight + 24
                            radius: Theme.radius.medium
                            color: themeBridge.surfaceAlt
                            border.color: themeBridge.border
                            border.width: 1

                            Text {
                                id: solText
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 12
                                text: root.idea.solution || ""
                                font.pixelSize: Theme.typography.sizeBody
                                color: themeBridge.textPrimary
                                wrapMode: Text.Wrap
                                lineHeight: 1.4
                            }
                        }
                    }

                    // 2 sütunlu meta özeti (Hedef Kullanıcı & Kaynak URL)
                    GridLayout {
                        Layout.fillWidth: true
                        columns: width >= 420 ? 2 : 1
                        columnSpacing: Theme.spacing.lg
                        rowSpacing: Theme.spacing.md

                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            spacing: Theme.spacing.xs

                            Text {
                                text: i18nBridge.tr("label_target_user", "Hedef Kullanıcı")
                                font.pixelSize: Theme.typography.sizeSmall
                                font.weight: Theme.typography.weightSemiBold
                                color: themeBridge.textSecondary
                            }

                            Text {
                                Layout.fillWidth: true
                                text: (root.idea && root.idea.targetUser && root.idea.targetUser.length > 0)
                                    ? root.idea.targetUser
                                    : i18nBridge.tr("summary_empty_meta", "Henüz belirtilmedi")
                                font.pixelSize: Theme.typography.sizeBody
                                color: (root.idea && root.idea.targetUser && root.idea.targetUser.length > 0)
                                    ? themeBridge.textPrimary
                                    : themeBridge.textMuted
                                wrapMode: Text.Wrap
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            spacing: Theme.spacing.xs
                            visible: Boolean(root.idea && root.idea.sourceLink && root.idea.sourceLink.length > 0)

                            Text {
                                text: i18nBridge.tr("label_source_url", "Kaynak URL")
                                font.pixelSize: Theme.typography.sizeSmall
                                font.weight: Theme.typography.weightSemiBold
                                color: themeBridge.textSecondary
                            }

                            Text {
                                Layout.fillWidth: true
                                text: root.idea.sourceLink || ""
                                font.pixelSize: Theme.typography.sizeBody
                                color: Theme.accent(themeBridge.currentTheme)
                                wrapMode: Text.WrapAnywhere

                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: projectSubitemsViewModel.openUrlOrPath(root.idea.sourceLink)
                                }
                            }
                        }
                    }

                    // Notlar
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Theme.spacing.xs
                        visible: Boolean(root.idea && root.idea.notes && root.idea.notes.length > 0)

                        Text {
                            text: i18nBridge.tr("label_notes", "Notlar")
                            font.pixelSize: Theme.typography.sizeSmall
                            font.weight: Theme.typography.weightSemiBold
                            color: themeBridge.textSecondary
                        }

                        Text {
                            text: root.idea.notes || ""
                            font.pixelSize: Theme.typography.sizeBody
                            color: themeBridge.textPrimary
                            wrapMode: Text.Wrap
                            lineHeight: 1.4
                            Layout.fillWidth: true
                        }
                    }

                    // Projeye dönüştürme ipucu (henüz dönüştürülmemişse)
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: hintRow.implicitHeight + 20
                        radius: Theme.radius.medium
                        color: Theme.accentAlpha(themeBridge.currentTheme, themeBridge.isDark ? 0.10 : 0.06)
                        border.width: 1
                        border.color: Theme.accentAlpha(themeBridge.currentTheme, themeBridge.isDark ? 0.30 : 0.20)
                        visible: Boolean(root.hasIdea && root.idea && root.idea.status !== "CONVERTED")

                        RowLayout {
                            id: hintRow
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 10

                            AppIcon {
                                name: "lightbulb"
                                size: 16
                                color: themeBridge.accentStart
                                Layout.alignment: Qt.AlignTop
                            }

                            Text {
                                Layout.fillWidth: true
                                text: i18nBridge.tr(
                                    "idea_convert_hint",
                                    "Hazır olduğunda bu fikri tek tıkla varsayılan aşamalarıyla birlikte bir projeye dönüştürebilirsin."
                                )
                                font.pixelSize: 12
                                color: themeBridge.textSecondary
                                wrapMode: Text.WordWrap
                                lineHeight: 1.35
                            }
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: themeBridge.border
            }

            // Alt Eylem Butonları
            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spacing.sm

                AppButton {
                    text: i18nBridge.tr("action_delete", "Sil")
                    btnVariant: "danger"
                    onClicked: {
                        if (root.hasIdea) {
                            root.deleteRequested(root.idea.id, root.idea.title || "")
                        }
                    }
                }

                Item { Layout.fillWidth: true }

                AppButton {
                    text: i18nBridge.tr("action_edit", "Düzenle")
                    iconName: "pencil"
                    btnVariant: "secondary"
                    onClicked: {
                        if (ideaDialogViewModel && root.hasIdea) {
                            ideaDialogViewModel.openEditDialog(root.idea.id)
                        }
                    }
                }

                AppButton {
                    text: i18nBridge.tr("ideas_convert_btn", "Projeye Dönüştür")
                    iconName: "plus"
                    btnVariant: "primary"
                    visible: Boolean(root.hasIdea && root.idea && root.idea.status !== "CONVERTED")
                    onClicked: {
                        if (ideaViewModel && root.hasIdea) {
                            ideaViewModel.convertToProject(root.idea.id)
                        }
                    }
                }
            }
        }
    }
}
