import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Proje görevleri sekmesi (hızlı ekleme ve liste).
ColumnLayout {
    id: root

    spacing: 8

    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        Text {
            text: i18nBridge.tr("tab_tasks_title", "Proje Görevleri:")
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: themeBridge.textSecondary
        }

        Text {
            text: "(" + (projectViewModel.selectedTasks ? projectViewModel.selectedTasks.length : 0) + ")"
            font.pixelSize: 12
            color: themeBridge.textMuted
        }

        Item { Layout.fillWidth: true }

        AppButton {
            btnVariant: "secondary"
            iconName: "external-link"
            text: i18nBridge.tr("tab_tasks_wbs_page", "WBS Sayfasında Aç")
            implicitHeight: 28
            onClicked: {
                if (taskViewModel && projectViewModel && projectViewModel.selectedProjectId > 0) {
                    taskViewModel.selectProject(projectViewModel.selectedProjectId);
                }
                navBridge.navigateTo("tasks");
            }
        }
    }

    // Hızlı Görev Ekleme Satırı
    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        AppTextInput {
            id: quickTaskInput
            placeholder: i18nBridge.tr("placeholder_new_task", "Yeni görev başlığı yazın...")
            Layout.fillWidth: true
            inputHeight: 36
            onAccepted: {
                if (quickTaskInput.text.trim()) {
                    projectViewModel.addTask(quickTaskInput.text.trim());
                    quickTaskInput.text = "";
                }
            }
        }

        AppButton {
            btnVariant: "primary"
            iconName: "plus"
            text: i18nBridge.tr("action_add", "Ekle")
            implicitHeight: 36
            onClicked: {
                if (quickTaskInput.text.trim()) {
                    projectViewModel.addTask(quickTaskInput.text.trim());
                    quickTaskInput.text = "";
                }
            }
        }
    }

    ListView {
        id: projectTasksList
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        spacing: 6
        boundsBehavior: Flickable.StopAtBounds
        model: projectViewModel.selectedTasks

        ScrollBar.vertical: AppScrollBar { }

        delegate: Rectangle {
            width: projectTasksList.width - (projectTasksList.contentHeight > projectTasksList.height ? 12 : 2)
            height: 42
            radius: Theme.radius.small
            color: modelData.has_children ? themeBridge.surfaceRaised : themeBridge.surfaceAlt
            border.color: themeBridge.border
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: (modelData.level || 0) * 18 + 10
                anchors.rightMargin: 8
                spacing: 8

                // Alt görev oku
                AppIcon {
                    visible: (modelData.level || 0) > 0
                    name: "corner-down-right"
                    size: 13
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignVCenter
                }

                // Durum Checkbox'ı
                Rectangle {
                    width: 18
                    height: 18
                    radius: 4
                    color: modelData.is_done ? themeBridge.success : "transparent"
                    border.color: modelData.is_done ? themeBridge.success : themeBridge.border
                    border.width: 1.5
                    Layout.alignment: Qt.AlignVCenter

                    AppIcon {
                        anchors.centerIn: parent
                        name: "check"
                        size: 12
                        color: "#FFFFFF"
                        visible: modelData.is_done
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: projectViewModel.toggleTaskStatus(modelData.id)
                    }
                }

                // WBS kodu
                Text {
                    visible: !!(modelData.wbs_code)
                    text: modelData.wbs_code || ""
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    color: themeBridge.accentStart
                    Layout.alignment: Qt.AlignVCenter
                }

                // Görev Başlığı
                Text {
                    text: modelData.title
                    font.pixelSize: 12
                    font.strikeout: modelData.is_done
                    font.weight: modelData.has_children ? Font.DemiBold : Font.Medium
                    color: modelData.is_done ? themeBridge.textMuted : themeBridge.textPrimary
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    Layout.alignment: Qt.AlignVCenter
                }

                // Öncelik Rozeti
                AppBadge {
                    visible: !!modelData.priority
                    text: {
                        var p = (modelData.priority || "MEDIUM").toUpperCase();
                        switch (p) {
                            case "CRITICAL": return i18nBridge.tr("priority_critical", "Kritik");
                            case "URGENT": return i18nBridge.tr("priority_urgent", "Acil");
                            case "HIGH": return i18nBridge.tr("priority_high", "Yüksek");
                            case "MEDIUM": return i18nBridge.tr("priority_medium", "Orta");
                            case "LOW": return i18nBridge.tr("priority_low", "Düşük");
                            default: return i18nBridge.tr("priority_medium", "Orta");
                        }
                    }
                    variant: {
                        var p = (modelData.priority || "MEDIUM").toUpperCase();
                        if (p === "CRITICAL" || p === "URGENT") return "danger";
                        if (p === "HIGH") return "warning";
                        if (p === "LOW") return "neutral";
                        return "accent";
                    }
                    size: "sm"
                    Layout.alignment: Qt.AlignVCenter
                }

                // Durum Rozeti (her durum belirgin semantik renkte)
                AppBadge {
                    text: {
                        var st = (modelData.status || "TODO").toUpperCase();
                        switch (st) {
                            case "DONE": return i18nBridge.tr("status_done", "Tamamlandı");
                            case "IN_PROGRESS": return i18nBridge.tr("status_in_progress", "Sürüyor");
                            case "BLOCKED": return i18nBridge.tr("status_blocked", "Engellendi");
                            case "WAITING": return i18nBridge.tr("task_status_waiting", "Bekliyor");
                            case "REVIEW": return i18nBridge.tr("status_review", "İncelemede");
                            default: return i18nBridge.tr("status_todo", "Yapılacak");
                        }
                    }
                    variant: {
                        var st = (modelData.status || "TODO").toUpperCase();
                        if (st === "DONE") return "success";
                        if (st === "IN_PROGRESS") return "accent";
                        if (st === "BLOCKED") return "danger";
                        if (st === "WAITING" || st === "REVIEW") return "warning";
                        return "neutral";
                    }
                    size: "sm"
                    Layout.alignment: Qt.AlignVCenter
                }

                // Vade Tarihi
                Text {
                    visible: !!modelData.due_date
                    text: modelData.due_date || ""
                    font.pixelSize: 11
                    color: themeBridge.textMuted
                    Layout.alignment: Qt.AlignVCenter
                }

                // Silme Butonu (28×28px rahat tıklama alanı)
                AppButton {
                    iconName: "trash-2"
                    iconSize: 14
                    btnVariant: "ghost"
                    implicitWidth: 28
                    implicitHeight: 28
                    onClicked: projectViewModel.deleteTask(modelData.id)
                    Layout.alignment: Qt.AlignVCenter

                    ToolTip.visible: hovered
                    ToolTip.text: i18nBridge.tr("action_delete", "Sil")
                    ToolTip.delay: 350
                }
            }
        }

        // Boş Durum
        Text {
            anchors.centerIn: parent
            visible: !projectViewModel.selectedTasks || projectViewModel.selectedTasks.length === 0
            text: i18nBridge.tr("no_tasks", "Bu projede henüz kayıtlı görev yok.")
            font.pixelSize: 12
            color: themeBridge.textMuted
        }
    }
}
