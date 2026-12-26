import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../../../components"
import "../../../theme"

// Proje kalıcı silme onay modalı.
Rectangle {
    id: modalRoot

    property bool isOpen: false
    property int projectId: 0
    property string projectTitle: ""

    signal confirmed(int projectId)
    signal cancelled()

    function open(id, title) {
        modalRoot.projectId = id;
        modalRoot.projectTitle = title || "";
        modalRoot.isOpen = true;
    }

    function close() {
        modalRoot.isOpen = false;
        modalRoot.cancelled();
    }

    anchors.fill: parent
    color: Qt.rgba(0, 0, 0, 0.62)
    visible: modalRoot.isOpen
    z: 10000

    Shortcut {
        sequence: "Escape"
        enabled: modalRoot.visible && modalRoot.isOpen
        onActivated: modalRoot.close()
    }

    MouseArea {
        anchors.fill: parent
        onClicked: modalRoot.close()
    }

    AppCard {
        width: Math.min(460, parent.width - 48)
        height: confirmCol.implicitHeight + 40
        anchors.centerIn: parent
        padding: 20

        MouseArea { anchors.fill: parent } // modal içi tıklama kapatmasın

        ColumnLayout {
            id: confirmCol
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
                    text: i18nBridge.tr("project_delete_title", "Projeyi Kalıcı Olarak Sil")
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
                    "project_delete_confirm",
                    "\"{title}\" projesi ve ilişkili tüm görev, karar, not ve kaynaklar kalıcı olarak silinecektir. Bu işlem geri alınamaz."
                ).replace("{title}", modalRoot.projectTitle)
                font.pixelSize: Theme.typography.sizeBody
                color: themeBridge.textSecondary
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Theme.spacing.sm

                Item { Layout.fillWidth: true }

                AppButton {
                    text: i18nBridge.tr("action_cancel", "İptal")
                    variant: "secondary"
                    onClicked: modalRoot.close()
                }

                AppButton {
                    text: i18nBridge.tr("project_delete_confirm_btn", "Evet, Sil")
                    variant: "danger"
                    onClicked: {
                        var idToDelete = modalRoot.projectId;
                        modalRoot.isOpen = false;
                        modalRoot.confirmed(idToDelete);
                    }
                }
            }
        }
    }
}
