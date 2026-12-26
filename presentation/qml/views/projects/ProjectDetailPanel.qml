import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../components"
import "../../theme"
import "detail"

AppCard {
    id: detailRoot
    objectName: "projectDetailPanel"
    padding: 20
    clip: true

    readonly property var p: projectViewModel.selectedProject
    readonly property bool hasProject: projectViewModel.selectedProjectId !== 0 && p && p.title !== undefined
    property int currentTab: 0

    signal deleteRequested(int projectId, string projectTitle)

    readonly property Item dialogHost: detailRoot.parent && detailRoot.parent.parent ? detailRoot.parent.parent : detailRoot
    // Sekmeler ilk ziyarette oluşturulur, sonra yalnızca görünürlükleri değişir.
    property var visitedTabs: ({ 0: true })

    onCurrentTabChanged: {
        if (visitedTabs[currentTab] === true) return
        var next = Object.assign({}, visitedTabs)
        next[currentTab] = true
        visitedTabs = next
    }

    function openDialog(loader, item) {
        loader.active = true
        loader.item.open(item)
    }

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

    // Tam Yükseklikli Tek Kart Proje Detay Düzeni (kutu içi kutu yok)
    ColumnLayout {
        anchors.fill: parent
        spacing: 14
        visible: detailRoot.hasProject

        ProjectHeader {
            Layout.fillWidth: true
            project: detailRoot.p
            onDeleteRequested: function(id, title) {
                detailRoot.deleteRequested(id, title);
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: themeBridge.border
            opacity: 0.6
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
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            Loader {
                objectName: "projectTabLoader_0"
                anchors.fill: parent
                active: detailRoot.visitedTabs[0] === true
                visible: detailRoot.currentTab === 0
                sourceComponent: Component {
                    ProjectSummaryTab {
                        project: detailRoot.p
                        onOpenTasksRequested: detailRoot.currentTab = 1
                    }
                }
            }

            Loader {
                objectName: "projectTabLoader_1"
                anchors.fill: parent
                active: detailRoot.visitedTabs[1] === true
                visible: detailRoot.currentTab === 1
                sourceComponent: Component {
                    ProjectTasksTab { }
                }
            }

            Loader {
                objectName: "projectTabLoader_2"
                anchors.fill: parent
                active: detailRoot.visitedTabs[2] === true
                visible: detailRoot.currentTab === 2
                sourceComponent: Component {
                    ProjectDecisionsTab {
                        onAddRequested: detailRoot.openDialog(decisionDialogLoader)
                        onEditRequested: function(item) { detailRoot.openDialog(decisionDialogLoader, item); }
                    }
                }
            }

            Loader {
                objectName: "projectTabLoader_3"
                anchors.fill: parent
                active: detailRoot.visitedTabs[3] === true
                visible: detailRoot.currentTab === 3
                sourceComponent: Component {
                    ProjectNotesTab {
                        onAddRequested: detailRoot.openDialog(noteDialogLoader)
                        onEditRequested: function(item) { detailRoot.openDialog(noteDialogLoader, item); }
                    }
                }
            }

            Loader {
                objectName: "projectTabLoader_4"
                anchors.fill: parent
                active: detailRoot.visitedTabs[4] === true
                visible: detailRoot.currentTab === 4
                sourceComponent: Component {
                    ProjectResourcesTab {
                        onAddRequested: detailRoot.openDialog(resourceDialogLoader)
                        onEditRequested: function(item) { detailRoot.openDialog(resourceDialogLoader, item); }
                    }
                }
            }

            Loader {
                objectName: "projectTabLoader_5"
                anchors.fill: parent
                active: detailRoot.visitedTabs[5] === true
                visible: detailRoot.currentTab === 5
                sourceComponent: Component {
                    ProjectOutputsTab { onAddRequested: detailRoot.openDialog(outputDialogLoader) }
                }
            }

            Loader {
                objectName: "projectTabLoader_6"
                anchors.fill: parent
                active: detailRoot.visitedTabs[6] === true
                visible: detailRoot.currentTab === 6
                sourceComponent: Component {
                    ProjectActivityTab { }
                }
            }
        }
    }

    // Modal diyaloglar ilk istekte oluşturulur; tüm ekranı kaplamak için üst kabuğa bağlanır
    Loader {
        id: outputDialogLoader
        active: false
        sourceComponent: Component { ProjectOutputDialog { host: detailRoot.dialogHost } }
    }
    Loader {
        id: decisionDialogLoader
        active: false
        sourceComponent: Component { ProjectDecisionDialog { host: detailRoot.dialogHost } }
    }
    Loader {
        id: noteDialogLoader
        active: false
        sourceComponent: Component { ProjectNoteDialog { host: detailRoot.dialogHost } }
    }
    Loader {
        id: resourceDialogLoader
        active: false
        sourceComponent: Component { ProjectResourceDialog { host: detailRoot.dialogHost } }
    }
}
