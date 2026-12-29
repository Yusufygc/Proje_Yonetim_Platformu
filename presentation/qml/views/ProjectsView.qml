import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../dialogs"
import "../theme"
import "projects"
import "projects/detail"

Item {
    id: projectsViewRoot
    anchors.fill: parent

    property string viewMode: "split" // "split" | "grid" | "table"
    property bool listCollapsed: false
    property string activeStatusFilter: "ALL"
    property string searchQuery: ""
    readonly property bool hasActiveFilter: activeStatusFilter !== "ALL" || searchQuery.trim().length > 0

    function clearAllFilters() {
        activeStatusFilter = "ALL";
        searchQuery = "";
        toolbar.clearSearch();
        projectViewModel.model.setStatusFilter("ALL");
        projectViewModel.model.setSearchQuery("");
    }

    // Kart ve tablo görünümleri ilk seçildiklerinde oluşturulur.
    property bool gridVisited: false
    property bool tableVisited: false
    onViewModeChanged: {
        if (viewMode === "grid") gridVisited = true;
        if (viewMode === "table") tableVisited = true;
    }

    function requestDeleteProject(projectId, projectTitle) {
        deleteConfirmLoader.active = true;
        deleteConfirmLoader.item.open(projectId, projectTitle);
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.spacing.xl
        spacing: Theme.spacing.md

        ProjectsToolbar {
            id: toolbar
            Layout.fillWidth: true
            viewMode: projectsViewRoot.viewMode
            listCollapsed: projectsViewRoot.listCollapsed
            activeStatusFilter: projectsViewRoot.activeStatusFilter
            onViewModeSelected: function(mode) { projectsViewRoot.viewMode = mode; }
            onToggleListRequested: projectsViewRoot.listCollapsed = !projectsViewRoot.listCollapsed
            onStatusFilterSelected: function(status) {
                projectsViewRoot.activeStatusFilter = status;
                projectViewModel.model.setStatusFilter(status);
            }
            onSearchTextChanged: function(query) {
                projectsViewRoot.searchQuery = query;
                projectViewModel.model.setSearchQuery(query);
            }
            onSortSelected: function(sortKey) {
                projectViewModel.model.setSortBy(sortKey);
            }
            onCreateProjectRequested: projectViewModel.openCreateDialog()
        }

        // Ana İçerik Alanı (Bölünmüş / Kartlar / Tablo)
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            // Bölünmüş Görünüm (Yeniden boyutlandırılabilir SplitView + Odak Modu)
            SplitView {
                id: projectsSplit
                anchors.fill: parent
                orientation: Qt.Horizontal
                clip: true
                visible: projectsViewRoot.viewMode === "split"

                handle: Rectangle {
                    implicitWidth: projectsViewRoot.listCollapsed ? 0 : 10
                    visible: !projectsViewRoot.listCollapsed
                    color: "transparent"

                    Rectangle {
                        anchors.centerIn: parent
                        width: 2
                        height: Math.min(parent.height, 84)
                        radius: 1
                        color: SplitHandle.hovered || SplitHandle.pressed ? themeBridge.accentStart : themeBridge.border
                    }
                }

                // Sol Proje Listesi Paneli
                AppCard {
                    visible: !projectsViewRoot.listCollapsed
                    SplitView.fillWidth: false
                    SplitView.preferredWidth: projectsViewRoot.listCollapsed ? 0 : 290
                    SplitView.minimumWidth: projectsViewRoot.listCollapsed ? 0 : 235
                    SplitView.maximumWidth: projectsViewRoot.listCollapsed ? 0 : Math.max(235, Math.min(420, Math.floor(projectsSplit.width * 0.40)))
                    SplitView.fillHeight: true
                    padding: 10
                    clip: true

                    ListView {
                        id: projectList
                        anchors.fill: parent
                        model: projectViewModel.model
                        clip: true
                        spacing: 6
                        boundsBehavior: Flickable.StopAtBounds

                        property int hoveredProjectId: -1

                        onVisibleChanged: {
                            if (!visible) hoveredProjectId = -1;
                        }

                        ScrollBar.vertical: AppScrollBar { }

                        delegate: ProjectListItem {
                            width: projectList.width - (projectList.contentHeight > projectList.height ? 12 : 2)
                            projectId: model.projectId
                            title: model.title
                            projectType: model.projectType
                            status: model.status
                            priority: model.priority
                            progress: model.progress
                            isSelected: projectViewModel.selectedProjectId === model.projectId
                            isHovered: projectList.hoveredProjectId === model.projectId
                            onHoverChanged: function(hovered) {
                                if (hovered) {
                                    projectList.hoveredProjectId = model.projectId;
                                } else if (projectList.hoveredProjectId === model.projectId) {
                                    projectList.hoveredProjectId = -1;
                                }
                            }
                            onClicked: projectViewModel.selectProject(model.projectId)
                        }

                        ColumnLayout {
                            anchors.centerIn: parent
                            width: parent.width - 24
                            spacing: Theme.spacing.sm
                            visible: projectList.count === 0

                            Text {
                                Layout.fillWidth: true
                                text: projectsViewRoot.hasActiveFilter
                                    ? i18nBridge.tr("projects_no_match", "Filtreyle eşleşen proje bulunamadı.")
                                    : i18nBridge.tr("projects_empty", "Henüz proje bulunmuyor.")
                                font.pixelSize: 12
                                color: themeBridge.textMuted
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.WordWrap
                            }

                            AppButton {
                                visible: projectsViewRoot.hasActiveFilter
                                text: i18nBridge.tr("projects_clear_filters", "Filtreleri Temizle")
                                variant: "secondary"
                                implicitHeight: 28
                                Layout.alignment: Qt.AlignHCenter
                                onClicked: projectsViewRoot.clearAllFilters()
                            }
                        }
                    }
                }

                // Sağ Proje Detay Paneli
                ProjectDetailPanel {
                    dialogHost: projectsViewRoot
                    SplitView.fillWidth: true
                    SplitView.minimumWidth: 420
                    SplitView.fillHeight: true
                    clip: true
                    onDeleteRequested: function(id, title) {
                        projectsViewRoot.requestDeleteProject(id, title);
                    }
                }
            }

            // Kartlar (Grid) Görünümü
            Loader {
                objectName: "gridViewLoader"
                anchors.fill: parent
                active: projectsViewRoot.gridVisited
                visible: projectsViewRoot.viewMode === "grid"
                sourceComponent: Component {
                    ProjectsGridView {
                        hasActiveFilter: projectsViewRoot.hasActiveFilter
                        onOpenProjectRequested: function(_id) { projectsViewRoot.viewMode = "split"; }
                        onClearFiltersRequested: projectsViewRoot.clearAllFilters()
                        onCreateProjectRequested: projectViewModel.openCreateDialog()
                    }
                }
            }

            // Tablo (Liste) Görünümü
            Loader {
                objectName: "tableViewLoader"
                anchors.fill: parent
                active: projectsViewRoot.tableVisited
                visible: projectsViewRoot.viewMode === "table"
                sourceComponent: Component {
                    ProjectsTableView {
                        hasActiveFilter: projectsViewRoot.hasActiveFilter
                        onOpenProjectRequested: function(_id) { projectsViewRoot.viewMode = "split"; }
                        onEditProjectRequested: function(id) {
                            projectViewModel.selectProject(id);
                            projectViewModel.openEditDialog(id);
                        }
                        onClearFiltersRequested: projectsViewRoot.clearAllFilters()
                        onCreateProjectRequested: projectViewModel.openCreateDialog()
                    }
                }
            }
        }
    }

    // Proje Ekle/Düzenle Diyaloğu
    Loader {
        objectName: "projectDialogLoader"
        anchors.fill: parent
        z: 9999
        active: projectViewModel ? projectViewModel.isDialogOpen : false
        sourceComponent: Component {
            ProjectDialog {
                onDeleteRequested: function(id, title) {
                    projectsViewRoot.requestDeleteProject(id, title);
                }
            }
        }
    }

    // Kalıcı Silme Onay Modalı
    Loader {
        id: deleteConfirmLoader
        objectName: "deleteConfirmLoader"
        anchors.fill: parent
        z: 10000
        active: false
        sourceComponent: Component {
            ProjectDeleteConfirmModal {
                onConfirmed: function(id) {
                    projectViewModel.deleteProject(id);
                    projectViewModel.closeDialog();
                }
            }
        }
    }
}
