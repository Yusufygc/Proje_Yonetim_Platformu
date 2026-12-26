import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"
import "detail"

Item {
    id: detailRoot

    readonly property var p: projectViewModel.selectedProject
    readonly property bool hasProject: projectViewModel.selectedProjectId !== 0 && p && p.title !== undefined
    property int currentTab: 0

    signal deleteRequested(int projectId, string projectTitle)

    // Boş Durum (Proje Seçilmemişken)
    ColumnLayout {
        anchors.centerIn: parent
        spacing: Theme.spacing.md
        visible: !detailRoot.hasProject

        AppIcon {
            Layout.alignment: Qt.AlignHCenter
            name: "folder"
            size: 40
            color: themeBridge.textMuted
        }

        Text {
            Layout.alignment: Qt.AlignHCenter
            text: i18nBridge.tr("detail_empty_message", "Bir proje seçin veya yeni proje oluşturun")
            font.pixelSize: Theme.typography.sizeBody
            color: themeBridge.textMuted
            horizontalAlignment: Text.AlignHCenter
        }

        AppButton {
            Layout.alignment: Qt.AlignHCenter
            variant: "primary"
            iconName: "plus"
            text: i18nBridge.tr("projects_new_btn", "Yeni Proje")
            onClicked: projectViewModel.openCreateDialog()
        }
    }

    // Tam Yükseklikli Proje Detay Düzeni (iç içe ScrollView yok)
    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: Theme.spacing.lg
        anchors.rightMargin: 4
        anchors.topMargin: 4
        anchors.bottomMargin: 0
        spacing: Theme.spacing.md
        visible: detailRoot.hasProject

        ProjectHeader {
            Layout.fillWidth: true
            project: detailRoot.p
            onDeleteRequested: function(id, title) {
                detailRoot.deleteRequested(id, title);
            }
        }

        ProjectStagesCard {
            Layout.fillWidth: true
        }

        ProjectTabBar {
            Layout.fillWidth: true
            currentTab: detailRoot.currentTab
            onTabSelected: function(index) { detailRoot.currentTab = index; }
        }

        // Aktif sekme kalan tüm dikey alanı kullanır ve kendi scroll'unu yönetir
        AppCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            padding: 14

            ProjectSummaryTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 0
                project: detailRoot.p
                onOpenTasksRequested: detailRoot.currentTab = 1
            }

            ProjectTasksTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 1
            }

            ProjectDecisionsTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 2
                onAddRequested: decisionDialog.open()
                onEditRequested: function(item) { decisionDialog.open(item); }
            }

            ProjectNotesTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 3
                onAddRequested: noteDialog.open()
                onEditRequested: function(item) { noteDialog.open(item); }
            }

            ProjectResourcesTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 4
                onAddRequested: resourceDialog.open()
                onEditRequested: function(item) { resourceDialog.open(item); }
            }

            ProjectOutputsTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 5
                onAddRequested: outputDialog.open()
            }

            ProjectActivityTab {
                anchors.fill: parent
                visible: detailRoot.currentTab === 6
            }
        }
    }

    // Modal diyaloglar tüm ekranı kaplamak için üst kabuğa bağlanır
    ProjectOutputDialog { id: outputDialog; host: detailRoot.parent && detailRoot.parent.parent ? detailRoot.parent.parent : detailRoot }
    ProjectDecisionDialog { id: decisionDialog; host: detailRoot.parent && detailRoot.parent.parent ? detailRoot.parent.parent : detailRoot }
    ProjectNoteDialog { id: noteDialog; host: detailRoot.parent && detailRoot.parent.parent ? detailRoot.parent.parent : detailRoot }
    ProjectResourceDialog { id: resourceDialog; host: detailRoot.parent && detailRoot.parent.parent ? detailRoot.parent.parent : detailRoot }
}
