import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../dialogs"
import "../theme"
import "ideas"

Item {
    id: ideasViewRoot
    anchors.fill: parent

    property string currentStatusFilter: "ALL"
    property int pendingDeleteId: 0
    property string pendingDeleteTitle: ""
    property bool deleteConfirmVisible: false

    function requestDeleteIdea(ideaId, ideaTitle) {
        pendingDeleteId = ideaId
        pendingDeleteTitle = ideaTitle || ""
        deleteConfirmVisible = true
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.spacing.xl
        spacing: Theme.spacing.lg

        // Üst Araç Çubuğu
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spacing.md

            // Başlık
            RowLayout {
                spacing: Theme.spacing.sm
                AppIcon {
                    name: "ideas"
                    size: 24
                    color: Theme.accent(themeBridge.currentTheme)
                }

                Text {
                    text: i18nBridge.tr("ideas_title", "Fikir Havuzu")
                    font.pixelSize: Theme.typography.sizeH2
                    font.weight: Theme.typography.weightBold
                    color: themeBridge.textPrimary
                }
            }

            Item { Layout.fillWidth: true }

            // Arama Kutusu
            AppTextInput {
                id: searchInput
                placeholder: i18nBridge.tr("ideas_search_placeholder", "Fikirlerde ara...")
                Layout.preferredWidth: 260
                Layout.maximumWidth: 320
                onTextChanged: {
                    if (ideaViewModel) ideaViewModel.setSearchQuery(text)
                }
            }

            // "+ Yeni Fikir" Butonu
            AppButton {
                text: i18nBridge.tr("ideas_add_btn", "Yeni Fikir")
                iconName: "plus"
                btnVariant: "primary"
                onClicked: {
                    if (ideaDialogViewModel) ideaDialogViewModel.openCreateDialog()
                }
            }
        }

        // Filtre Hapları (Filter Pills)
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.spacing.sm

            Repeater {
                model: [
                    { "text": i18nBridge.tr("filter_all", "Tümü"), "value": "ALL" },
                    { "text": i18nBridge.tr("idea_status_raw", "Ham Fikir"), "value": "RAW" },
                    { "text": i18nBridge.tr("idea_status_reviewing", "İnceleniyor"), "value": "REVIEWING" },
                    { "text": i18nBridge.tr("idea_status_validating", "Doğrulanıyor"), "value": "VALIDATING" },
                    { "text": i18nBridge.tr("idea_status_converted", "Projeye Dönüştürüldü"), "value": "CONVERTED" },
                    { "text": i18nBridge.tr("idea_status_deferred", "Ertelendi"), "value": "DEFERRED" }
                ]

                Rectangle {
                    id: pill
                    implicitWidth: pillText.implicitWidth + 24
                    implicitHeight: 32
                    radius: 16

                    property bool isActive: ideasViewRoot.currentStatusFilter === modelData.value

                    color: isActive ? Theme.accent(themeBridge.currentTheme) : themeBridge.surface
                    border.color: isActive ? Theme.accent(themeBridge.currentTheme) : themeBridge.border
                    border.width: 1

                    Behavior on color { ColorAnimation { duration: Theme.animation.fast } }

                    Text {
                        id: pillText
                        anchors.centerIn: parent
                        text: modelData.text
                        font.pixelSize: Theme.typography.sizeSmall
                        font.weight: pill.isActive ? Theme.typography.weightSemiBold : Theme.typography.weightNormal
                        color: pill.isActive ? "#FFFFFF" : themeBridge.textSecondary
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            ideasViewRoot.currentStatusFilter = modelData.value
                            if (ideaViewModel) ideaViewModel.setStatusFilter(modelData.value)
                        }
                    }
                }
            }
        }

        // Ana İçerik Bölünmüş Görünüm (SplitView)
        SplitView {
            id: ideasSplit
            Layout.fillWidth: true
            Layout.fillHeight: true
            orientation: Qt.Horizontal
            clip: true

            handle: Rectangle {
                implicitWidth: 8
                color: "transparent"
                Rectangle {
                    anchors.centerIn: parent
                    width: 2
                    height: parent.height
                    radius: 1
                    color: SplitHandle.hovered || SplitHandle.pressed ? Theme.accent(themeBridge.currentTheme) : themeBridge.border
                }
            }

            // Sol Panel: Fikir Listesi
            AppCard {
                SplitView.fillWidth: false
                SplitView.preferredWidth: 360
                SplitView.minimumWidth: 260
                SplitView.maximumWidth: Math.max(260, Math.min(440, Math.floor(ideasSplit.width * 0.42)))
                SplitView.fillHeight: true
                padding: 10
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    spacing: Theme.spacing.sm

                    ListView {
                        id: ideaListView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: ideaViewModel ? ideaViewModel.ideaModel : null
                        spacing: Theme.spacing.sm
                        boundsBehavior: Flickable.StopAtBounds

                        property int hoveredIdeaId: -1

                        onVisibleChanged: {
                            if (!visible) hoveredIdeaId = -1
                        }

                        ScrollBar.vertical: AppScrollBar {
                            id: ideaScrollBar
                        }

                        delegate: IdeaCard {
                            onDeleteRequested: function(ideaId, ideaTitle) {
                                ideasViewRoot.requestDeleteIdea(ideaId, ideaTitle)
                            }
                        }

                        // Boş Durum
                        Item {
                            anchors.centerIn: parent
                            width: 260
                            height: 180
                            visible: ideaListView.count === 0

                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: Theme.spacing.md

                                AppIcon {
                                    name: "ideas"
                                    size: 40
                                    color: themeBridge.textMuted
                                    Layout.alignment: Qt.AlignHCenter
                                }

                                Text {
                                    text: i18nBridge.tr("ideas_empty", "Henüz fikir yok")
                                    font.pixelSize: Theme.typography.sizeH3
                                    font.weight: Theme.typography.weightSemiBold
                                    color: themeBridge.textPrimary
                                    Layout.alignment: Qt.AlignHCenter
                                }

                                AppButton {
                                    text: i18nBridge.tr("ideas_add_btn", "+ Yeni Fikir")
                                    btnVariant: "primary"
                                    Layout.alignment: Qt.AlignHCenter
                                    onClicked: {
                                        if (ideaDialogViewModel) ideaDialogViewModel.openCreateDialog()
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Sağ Panel: Fikir Detay Paneli
            IdeaDetailPanel {
                SplitView.fillWidth: true
                SplitView.minimumWidth: 420
                SplitView.fillHeight: true
                clip: true
                onDeleteRequested: function(ideaId, ideaTitle) {
                    ideasViewRoot.requestDeleteIdea(ideaId, ideaTitle)
                }
            }
        }
    }

    // Modal Fikir Dialogu (ilk açılışta tembel yüklenir)
    Loader {
        id: ideaDialogLoader
        objectName: "ideaDialogLoader"
        anchors.fill: parent
        z: 999
        active: ideaDialogViewModel ? ideaDialogViewModel.isDialogOpen : false
        sourceComponent: Component {
            IdeaDialog { }
        }
    }

    // Fikir Silme Onay Modalı
    Rectangle {
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.62)
        visible: ideasViewRoot.deleteConfirmVisible
        z: 10000

        Shortcut {
            sequence: "Escape"
            enabled: ideasViewRoot.visible && ideasViewRoot.deleteConfirmVisible
            onActivated: ideasViewRoot.deleteConfirmVisible = false
        }

        MouseArea {
            anchors.fill: parent
            onClicked: ideasViewRoot.deleteConfirmVisible = false
        }

        AppCard {
            width: Math.min(440, parent.width - 48)
            height: ideaDelCol.implicitHeight + 40
            anchors.centerIn: parent
            padding: 20

            MouseArea { anchors.fill: parent }

            ColumnLayout {
                id: ideaDelCol
                anchors.fill: parent
                spacing: Theme.spacing.lg

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spacing.md

                    AppIcon {
                        name: "trash"
                        size: 22
                        color: themeBridge.danger
                        Layout.alignment: Qt.AlignVCenter
                    }

                    Text {
                        text: i18nBridge.tr("idea_delete_title", "Fikri Kalıcı Olarak Sil")
                        font.pixelSize: Theme.typography.sizeH3
                        font.weight: Theme.typography.weightBold
                        color: themeBridge.textPrimary
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                    }
                }

                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    lineHeight: 1.35
                    text: i18nBridge.tr(
                        "idea_delete_confirm",
                        "\"{title}\" fikri kalıcı olarak silinecektir. Bu işlem geri alınamaz."
                    ).replace("{title}", ideasViewRoot.pendingDeleteTitle)
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Theme.spacing.sm

                    Item { Layout.fillWidth: true }

                    AppButton {
                        text: i18nBridge.tr("action_cancel", "İptal")
                        btnVariant: "secondary"
                        onClicked: ideasViewRoot.deleteConfirmVisible = false
                    }

                    AppButton {
                        text: i18nBridge.tr("project_delete_confirm_btn", "Evet, Sil")
                        btnVariant: "danger"
                        onClicked: {
                            var delId = ideasViewRoot.pendingDeleteId
                            ideasViewRoot.deleteConfirmVisible = false
                            if (ideaViewModel && delId > 0) {
                                ideaViewModel.deleteIdea(delId)
                            }
                        }
                    }
                }
            }
        }
    }
}
