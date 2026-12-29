import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

// Ctrl+K komut paleti içinden sesli destekli hızlı görev / fikir ekleme paneli.
ColumnLayout {
    id: root

    property string mode: "task" // "task" | "idea"
    signal backRequested()
    signal submitted()

    readonly property bool isTaskMode: mode === "task"
    readonly property var projectItems: {
        if (!taskViewModel || !taskViewModel.projects) return []
        var list = []
        for (var i = 0; i < taskViewModel.projects.length; i++) {
            var p = taskViewModel.projects[i]
            list.push({ "text": p.title, "value": p.id })
        }
        return list
    }
    readonly property bool hasProjects: projectItems.length > 0

    spacing: 14

    function reset() {
        captureInput.text = ""
        syncDefaultProject()
    }

    function syncDefaultProject() {
        if (!isTaskMode || !hasProjects) return
        var preferred = taskViewModel ? taskViewModel.selectedProjectId : 0
        for (var i = 0; i < projectItems.length; i++) {
            if (projectItems[i].value === preferred) {
                projectCombo.selectedValue = preferred
                return
            }
        }
        projectCombo.selectedValue = projectItems[0].value
    }

    function focusInput() {
        Qt.callLater(function() { captureInput.focusInput() })
    }

    function submit() {
        var cleaned = captureInput.text.trim()
        if (cleaned.length === 0) return
        var ok = false
        if (isTaskMode) {
            var pid = projectCombo.selectedValue ? Number(projectCombo.selectedValue) : 0
            if (pid <= 0) return
            ok = searchViewModel.quickCreateTask(pid, cleaned)
        } else {
            ok = searchViewModel.quickCreateIdea(cleaned)
        }
        if (ok) {
            captureInput.text = ""
            root.submitted()
        }
    }

    onModeChanged: syncDefaultProject()
    onVisibleChanged: {
        if (visible) {
            syncDefaultProject()
            focusInput()
        }
    }

    Shortcut {
        sequences: ["Return", "Enter"]
        enabled: root.visible && !captureInput.hasTextFocus
        onActivated: root.submit()
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10

        AppButton {
            text: i18nBridge.tr("quick_capture_back", "Geri")
            iconName: "chevron-left"
            variant: "secondary"
            implicitHeight: 30
            onClicked: root.backRequested()
        }

        AppIcon {
            name: root.isTaskMode ? "square-check" : "lightbulb"
            size: 16
            color: themeBridge.accentStart
        }

        Text {
            text: root.isTaskMode
                ? i18nBridge.tr("search_cmd_quick_task", "Hızlı Görev Ekle")
                : i18nBridge.tr("search_cmd_quick_idea", "Hızlı Fikir Ekle")
            font.pixelSize: 15
            font.weight: Font.DemiBold
            color: themeBridge.textPrimary
            Layout.fillWidth: true
        }
    }

    Rectangle {
        Layout.fillWidth: true
        height: 1
        color: themeBridge.border
    }

    AppComboBox {
        id: projectCombo
        visible: root.isTaskMode && root.hasProjects
        label: i18nBridge.tr("quick_capture_project_label", "Proje")
        Layout.fillWidth: true
        model: root.projectItems
    }

    Text {
        visible: root.isTaskMode && !root.hasProjects
        text: i18nBridge.tr("quick_capture_no_project", "Önce bir proje oluşturun")
        font.pixelSize: 12
        color: themeBridge.warning
    }

    AppTextInput {
        id: captureInput
        Layout.fillWidth: true
        showVoiceInput: true
        readOnly: root.isTaskMode && !root.hasProjects
        placeholder: root.isTaskMode
            ? i18nBridge.tr("quick_capture_task_placeholder", "Görev başlığını yaz veya mikrofonla söyle...")
            : i18nBridge.tr("quick_capture_idea_placeholder", "Fikir başlığını yaz veya mikrofonla söyle...")
        onAccepted: root.submit()
    }

    Item { Layout.fillHeight: true }

    RowLayout {
        Layout.fillWidth: true
        spacing: 12

        Text {
            text: i18nBridge.tr("quick_capture_save_hint", "Enter ile kaydet · Esc ile geri dön")
            font.pixelSize: 11
            color: themeBridge.textMuted
            Layout.fillWidth: true
        }

        AppButton {
            text: i18nBridge.tr("action_save", "Kaydet")
            variant: "primary"
            enabled: captureInput.text.trim().length > 0 && (!root.isTaskMode || root.hasProjects)
            onClicked: root.submit()
        }
    }
}
