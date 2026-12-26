import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme"
import "memo"

Item {
    id: memoViewRoot
    anchors.fill: parent

    property int pendingDeleteId: 0
    property string pendingDeleteTitle: ""
    property bool deleteConfirmVisible: false

    function requestDeleteMemo(memoId, memoTitle) {
        pendingDeleteId = memoId
        pendingDeleteTitle = memoTitle || i18nBridge.tr("untitled_note", "İsimsiz Not")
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

            RowLayout {
                spacing: Theme.spacing.sm
                AppIcon {
                    name: "note-sticky"
                    size: 24
                    color: Theme.accent(themeBridge.currentTheme)
                }

                Text {
                    text: i18nBridge.tr("memo_title", "Notlarım")
                    font.pixelSize: Theme.typography.sizeH2
                    font.weight: Theme.typography.weightBold
                    color: themeBridge.textPrimary
                }
            }

            Item { Layout.fillWidth: true }

            // Arama Kutusu
            AppTextInput {
                id: searchInput
                placeholder: i18nBridge.tr("memo_search_placeholder", "Notlarda ara...")
                Layout.preferredWidth: 260
                Layout.maximumWidth: 320
                onTextChanged: {
                    if (memoViewModel) memoViewModel.setSearchQuery(text)
                }
            }

            // "+ Yeni Not Ekle" Butonu
            AppButton {
                text: i18nBridge.tr("memo_new_btn", "Yeni Not")
                iconName: "plus"
                btnVariant: "primary"
                onClicked: {
                    if (memoViewModel) memoViewModel.createMemo()
                }
            }
        }

        // Ana İçerik: Bölünmüş Görünüm (SplitView)
        SplitView {
            id: memoSplit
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

            // Sol Panel: Yapışkan Notlar Listesi
            AppCard {
                SplitView.fillWidth: false
                SplitView.preferredWidth: 320
                SplitView.minimumWidth: 240
                SplitView.maximumWidth: Math.max(240, Math.min(420, Math.floor(memoSplit.width * 0.40)))
                SplitView.fillHeight: true
                padding: 10
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    spacing: Theme.spacing.sm

                    ListView {
                        id: memoListView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: memoViewModel ? memoViewModel.memoModel : null
                        spacing: Theme.spacing.sm
                        boundsBehavior: Flickable.StopAtBounds

                        property int hoveredMemoId: -1

                        onVisibleChanged: {
                            if (!visible) hoveredMemoId = -1
                        }

                        ScrollBar.vertical: AppScrollBar {
                            id: memoScrollBar
                        }

                        delegate: MemoCard {
                            onDeleteRequested: function(memoId, memoTitle) {
                                memoViewRoot.requestDeleteMemo(memoId, memoTitle)
                            }
                        }

                        // Boş Durum
                        Item {
                            anchors.centerIn: parent
                            width: 260
                            height: 180
                            visible: memoListView.count === 0

                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: Theme.spacing.md

                                AppIcon {
                                    name: "note-sticky"
                                    size: 40
                                    color: themeBridge.textMuted
                                    Layout.alignment: Qt.AlignHCenter
                                }

                                Text {
                                    text: i18nBridge.tr("memo_empty_title", "Henüz not yok")
                                    font.pixelSize: Theme.typography.sizeH3
                                    font.weight: Theme.typography.weightSemiBold
                                    color: themeBridge.textPrimary
                                    Layout.alignment: Qt.AlignHCenter
                                }

                                AppButton {
                                    text: i18nBridge.tr("memo_new_btn", "+ Yeni Not")
                                    btnVariant: "primary"
                                    Layout.alignment: Qt.AlignHCenter
                                    onClicked: {
                                        if (memoViewModel) memoViewModel.createMemo()
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Sağ Panel: Zengin Metin ve Çizim Editörü
            MemoEditor {
                id: memoEditor
                SplitView.fillWidth: true
                SplitView.minimumWidth: 440
                SplitView.fillHeight: true
                clip: true
                onDeleteRequested: function(memoId, memoTitle) {
                    memoViewRoot.requestDeleteMemo(memoId, memoTitle)
                }
            }
        }
    }

    // Not Silme Onay Modalı
    Rectangle {
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.62)
        visible: memoViewRoot.deleteConfirmVisible
        z: 10000

        Shortcut {
            sequence: "Escape"
            enabled: memoViewRoot.visible && memoViewRoot.deleteConfirmVisible
            onActivated: memoViewRoot.deleteConfirmVisible = false
        }

        MouseArea {
            anchors.fill: parent
            onClicked: memoViewRoot.deleteConfirmVisible = false
        }

        AppCard {
            width: Math.min(440, parent.width - 48)
            height: memoDelCol.implicitHeight + 40
            anchors.centerIn: parent
            padding: 20

            MouseArea { anchors.fill: parent }

            ColumnLayout {
                id: memoDelCol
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
                        text: i18nBridge.tr("memo_delete_title", "Notu Kalıcı Olarak Sil")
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
                        "memo_delete_confirm",
                        "\"{title}\" notu kalıcı olarak silinecektir. Bu işlem geri alınamaz."
                    ).replace("{title}", memoViewRoot.pendingDeleteTitle)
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
                        onClicked: memoViewRoot.deleteConfirmVisible = false
                    }

                    AppButton {
                        text: i18nBridge.tr("project_delete_confirm_btn", "Evet, Sil")
                        btnVariant: "danger"
                        onClicked: {
                            var delId = memoViewRoot.pendingDeleteId
                            memoViewRoot.deleteConfirmVisible = false
                            if (memoViewModel && delId > 0) {
                                memoEditor.prepareForDelete(delId)
                                memoViewModel.deleteMemo(delId)
                            }
                        }
                    }
                }
            }
        }
    }
}
