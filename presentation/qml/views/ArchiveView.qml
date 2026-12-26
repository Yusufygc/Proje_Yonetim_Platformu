import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"

Item {
    id: archiveViewRoot
    anchors.fill: parent

    property int pendingDeleteId: 0
    property string pendingDeleteTitle: ""
    property bool confirmModalVisible: false
    property string searchQuery: ""

    readonly property var filteredProjects: {
        var all = archiveViewModel.archivedProjects || [];
        var q = searchQuery.trim().toLowerCase();
        if (!q) return all;
        var out = [];
        for (var i = 0; i < all.length; i++) {
            var p = all[i];
            var t = (p.title || "").toLowerCase();
            var d = (p.shortDescription || "").toLowerCase();
            if (t.indexOf(q) !== -1 || d.indexOf(q) !== -1) {
                out.push(p);
            }
        }
        return out;
    }

    Component.onCompleted: {
        archiveViewModel.loadArchivedProjects();
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 20

        // ── Başlık, Sayaç ve Arama ──────────────────────────────────────────
        RowLayout {
            Layout.fillWidth: true
            spacing: 16

            Column {
                Layout.fillWidth: true
                spacing: 4

                Row {
                    spacing: 10

                    Text {
                        text: i18nBridge.tr("nav_archive", "Arşiv")
                        font.pixelSize: Theme.typography.sizeH1
                        font.weight: Theme.typography.weightBold
                        color: themeBridge.textPrimary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    AppBadge {
                        text: archiveViewModel.count + " " + i18nBridge.tr("archive_count_suffix", "proje")
                        variant: "neutral"
                        size: "sm"
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Text {
                    text: i18nBridge.tr("archive_subtitle", "Arşivlenen projeleri geri yükleyebilir veya kalıcı olarak silebilirsiniz.")
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                }
            }

            // Arama Kutusu (arşivde öğe varsa göster)
            Rectangle {
                visible: archiveViewModel.count > 0
                Layout.preferredWidth: 240
                Layout.preferredHeight: 36
                Layout.alignment: Qt.AlignVCenter
                radius: Theme.radius.medium
                color: themeBridge.surface
                border.width: 1
                border.color: archiveSearchInput.activeFocus ? themeBridge.accentStart : themeBridge.border

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 8
                    spacing: 6

                    AppIcon {
                        name: "search"
                        size: 15
                        color: themeBridge.textMuted
                    }

                    TextInput {
                        id: archiveSearchInput
                        Layout.fillWidth: true
                        font.pixelSize: Theme.typography.sizeBody
                        color: themeBridge.textPrimary
                        selectByMouse: true
                        clip: true
                        onTextChanged: archiveViewRoot.searchQuery = text

                        Text {
                            anchors.fill: parent
                            verticalAlignment: Text.AlignVCenter
                            text: i18nBridge.tr("archive_search_placeholder", "Arşivde ara...")
                            color: themeBridge.textMuted
                            font.pixelSize: Theme.typography.sizeBody
                            elide: Text.ElideRight
                            visible: !archiveSearchInput.text && !archiveSearchInput.activeFocus
                        }
                    }

                    AppButton {
                        visible: archiveSearchInput.text.length > 0
                        iconName: "x"
                        iconSize: 13
                        variant: "ghost"
                        implicitWidth: 24
                        implicitHeight: 24
                        onClicked: archiveSearchInput.text = ""
                    }
                }
            }
        }

        // ── Boş Durum (Hiç arşivlenmiş proje yok) ───────────────────────────
        AppCard {
            Layout.fillWidth: true
            Layout.preferredHeight: 280
            visible: archiveViewModel.count === 0

            Column {
                anchors.centerIn: parent
                spacing: 12

                AppIcon {
                    name: "archive"
                    size: 48
                    color: themeBridge.textMuted
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: i18nBridge.tr("archive_empty", "Arşivlenmiş proje yok.")
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    color: themeBridge.textPrimary
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: i18nBridge.tr("archive_empty_desc", "Projeler sayfasından projeleri arşivleyebilirsiniz.")
                    font.pixelSize: 13
                    color: themeBridge.textSecondary
                }
            }
        }

        // ── Arama Sonucu Yok Durumu ─────────────────────────────────────────
        AppCard {
            Layout.fillWidth: true
            Layout.preferredHeight: 200
            visible: archiveViewModel.count > 0 && archiveViewRoot.filteredProjects.length === 0

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 12

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: i18nBridge.tr("archive_no_match", "Aramayla eşleşen arşivlenmiş proje bulunamadı.")
                    font.pixelSize: Theme.typography.sizeBody
                    color: themeBridge.textSecondary
                }

                AppButton {
                    Layout.alignment: Qt.AlignHCenter
                    text: i18nBridge.tr("projects_clear_filters", "Filtreleri Temizle")
                    variant: "secondary"
                    onClicked: archiveSearchInput.text = ""
                }
            }
        }

        // ── Arşiv Listesi ───────────────────────────────────────────────────
        ScrollView {
            id: archiveScroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            visible: archiveViewRoot.filteredProjects.length > 0

            ScrollBar.vertical: AppScrollBar { }

            Column {
                width: archiveScroll.availableWidth - (archiveScroll.contentHeight > archiveScroll.height ? 12 : 0)
                spacing: 10

                Repeater {
                    model: archiveViewRoot.filteredProjects

                    AppCard {
                        width: parent.width
                        height: 76
                        padding: 14

                        RowLayout {
                            anchors.fill: parent
                            spacing: 14

                            Rectangle {
                                width: 40
                                height: 40
                                radius: 8
                                color: themeBridge.surfaceAlt
                                border.width: 1
                                border.color: themeBridge.border
                                Layout.alignment: Qt.AlignVCenter

                                AppIcon {
                                    name: "archive"
                                    size: 18
                                    color: themeBridge.textMuted
                                    anchors.centerIn: parent
                                }
                            }

                            Column {
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                spacing: 4

                                Row {
                                    spacing: 8

                                    Text {
                                        text: modelData.title
                                        font.pixelSize: 14
                                        font.weight: Font.DemiBold
                                        color: themeBridge.textPrimary
                                        elide: Text.ElideRight
                                        maximumLineCount: 1
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    AppBadge {
                                        text: modelData.statusLabel
                                        variant: "neutral"
                                        size: "sm"
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                Text {
                                    text: modelData.shortDescription || i18nBridge.tr("common_no_desc", "Açıklama belirtilmemiş")
                                    font.pixelSize: 12
                                    color: themeBridge.textSecondary
                                    elide: Text.ElideRight
                                    maximumLineCount: 1
                                    width: parent.width
                                }
                            }

                            RowLayout {
                                Layout.alignment: Qt.AlignVCenter
                                spacing: 8

                                AppButton {
                                    text: i18nBridge.tr("action_restore", "Geri Al")
                                    variant: "secondary"
                                    implicitHeight: 34
                                    onClicked: archiveViewModel.restoreProject(modelData.id)
                                }

                                AppButton {
                                    text: i18nBridge.tr("action_delete", "Kalıcı Sil")
                                    variant: "danger"
                                    implicitHeight: 34
                                    onClicked: {
                                        archiveViewRoot.pendingDeleteId = modelData.id;
                                        archiveViewRoot.pendingDeleteTitle = modelData.title;
                                        archiveViewRoot.confirmModalVisible = true;
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // ── Silme Onay Modalı ───────────────────────────────────────────────────
    Rectangle {
        id: confirmModal
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.62)
        visible: archiveViewRoot.confirmModalVisible
        z: 999

        Shortcut {
            sequence: "Escape"
            enabled: archiveViewRoot.confirmModalVisible
            onActivated: archiveViewRoot.confirmModalVisible = false
        }

        MouseArea {
            anchors.fill: parent
            onClicked: archiveViewRoot.confirmModalVisible = false
        }

        AppCard {
            width: Math.min(440, parent.width - 48)
            height: archiveDelCol.implicitHeight + 40
            anchors.centerIn: parent
            padding: 20

            MouseArea { anchors.fill: parent }

            ColumnLayout {
                id: archiveDelCol
                anchors.fill: parent
                spacing: 16

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12

                    AppIcon {
                        name: "trash"
                        size: 22
                        color: themeBridge.danger
                        Layout.alignment: Qt.AlignVCenter
                    }

                    Text {
                        text: i18nBridge.tr("archive_delete_title", "Projeyi Kalıcı Olarak Sil")
                        font.pixelSize: 16
                        font.weight: Font.Bold
                        color: themeBridge.textPrimary
                        Layout.fillWidth: true
                    }
                }

                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    lineHeight: 1.35
                    text: i18nBridge.tr(
                        "archive_delete_confirm",
                        "Bu proje ve ilişkili tüm görevler, notlar ve kaynaklar kalıcı olarak silinecektir. Bu işlem geri alınamaz."
                    )
                    font.pixelSize: 13
                    color: themeBridge.textSecondary
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Item { Layout.fillWidth: true }

                    AppButton {
                        text: i18nBridge.tr("action_cancel", "Vazgeç")
                        variant: "secondary"
                        onClicked: archiveViewRoot.confirmModalVisible = false
                    }

                    AppButton {
                        text: i18nBridge.tr("action_delete_confirm", "Evet, Kalıcı Olarak Sil")
                        variant: "danger"
                        onClicked: {
                            archiveViewModel.deleteProject(archiveViewRoot.pendingDeleteId);
                            archiveViewRoot.confirmModalVisible = false;
                        }
                    }
                }
            }
        }
    }
}
