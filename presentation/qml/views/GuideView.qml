import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "../theme"
import "guide"
import "guide/GuideContent.js" as GuideContent

Item {
    id: guideRoot
    anchors.fill: parent

    property int selectedIndex: 0
    readonly property string langToken: i18nBridge.currentLanguage
    readonly property var chapters: {
        void(langToken)
        return GuideContent.buildChapters(i18nBridge)
    }
    readonly property var activeChapter: chapters[Math.max(0, Math.min(selectedIndex, chapters.length - 1))]

    function selectChapter(idx) {
        var clamped = Math.max(0, Math.min(idx, chapters.length - 1))
        if (selectedIndex !== clamped) {
            selectedIndex = clamped
        }
        detailScroll.ScrollBar.vertical.position = 0
        if (detailScroll.innerFlick && detailScroll.innerFlick.contentY !== undefined) {
            detailScroll.innerFlick.contentY = 0
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 20

        // Sol İçindekiler Paneli
        AppCard {
            Layout.preferredWidth: 236
            Layout.fillHeight: true
            padding: 12

            ColumnLayout {
                anchors.fill: parent
                spacing: 12

                Column {
                    Layout.fillWidth: true
                    spacing: 2

                    Text {
                        text: i18nBridge.tr("guide_title", "Kullanma Kılavuzu")
                        font.pixelSize: 16
                        font.weight: Font.Bold
                        color: themeBridge.textPrimary
                    }

                    Text {
                        text: i18nBridge.tr("guide_toc_title", "Bölümler")
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                        color: themeBridge.textMuted
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: themeBridge.border
                }

                ScrollView {
                    id: tocScroll
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: availableWidth
                    clip: true

                    ScrollBar.vertical: AppScrollBar { }

                    Column {
                        width: tocScroll.availableWidth - 4
                        spacing: 4

                        Repeater {
                            model: guideRoot.chapters

                            Rectangle {
                                readonly property bool isActive: guideRoot.selectedIndex === index
                                width: parent.width
                                height: 38
                                radius: 8
                                color: {
                                    if (isActive) return Theme.accentAlpha(themeBridge.currentTheme, 0.16)
                                    if (tocMouse.containsMouse) return themeBridge.hoverOverlay
                                    return "transparent"
                                }
                                border.width: isActive ? 1 : 0
                                border.color: isActive ? themeBridge.accentStart : "transparent"

                                Row {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 10

                                    AppIcon {
                                        name: modelData.icon
                                        size: 15
                                        color: isActive ? themeBridge.accentStart : themeBridge.textSecondary
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: modelData.title
                                        font.pixelSize: 12
                                        font.weight: isActive ? Font.DemiBold : Font.Medium
                                        color: isActive ? themeBridge.textPrimary : themeBridge.textSecondary
                                        elide: Text.ElideRight
                                        width: parent.width - 28
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                MouseArea {
                                    id: tocMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: guideRoot.selectChapter(index)
                                }
                            }
                        }
                    }
                }
            }
        }

        // Sağ Bölüm İçeriği
        ScrollView {
            id: detailScroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true

            readonly property var innerFlick: contentItem

            ScrollBar.vertical: AppScrollBar { }

            Column {
                id: detailCol
                width: detailScroll.availableWidth - 16
                spacing: 18

                // Üst Başlık ve Sayfaya Git Butonu
                RowLayout {
                    width: parent.width
                    spacing: 16

                    Column {
                        Layout.fillWidth: true
                        spacing: 4

                        Row {
                            spacing: 10

                            AppIcon {
                                name: guideRoot.activeChapter.icon
                                size: 22
                                color: themeBridge.accentStart
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: guideRoot.activeChapter.title
                                font.pixelSize: 22
                                font.weight: Font.Bold
                                color: themeBridge.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            width: parent.width
                            text: guideRoot.activeChapter.summary
                            font.pixelSize: 13
                            color: themeBridge.textSecondary
                            wrapMode: Text.WordWrap
                        }
                    }

                    AppButton {
                        visible: guideRoot.activeChapter.targetPage !== ""
                        text: i18nBridge.tr("guide_open_page", "Bu Sayfaya Git")
                        iconName: "arrow-right"
                        variant: "primary"
                        onClicked: navBridge.navigateTo(guideRoot.activeChapter.targetPage)
                    }
                }

                // Ekran Görüntüsü Kartı
                GuideScreenshotCard {
                    width: parent.width
                    imageSource: Qt.resolvedUrl("../../../resources/images/guide/" + guideRoot.activeChapter.image)
                    caption: guideRoot.activeChapter.caption
                    onPreviewRequested: function(source, text) { lightbox.show(source, text) }
                }

                // Nasıl Kullanılır? — Numaralı Adımlar
                AppCard {
                    width: parent.width
                    padding: 18
                    implicitHeight: stepsCol.implicitHeight + 2 * padding

                    Column {
                        id: stepsCol
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        spacing: 12

                        Text {
                            text: i18nBridge.tr("guide_how_to_title", "Nasıl Kullanılır?")
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            color: themeBridge.textPrimary
                        }

                        Repeater {
                            model: guideRoot.activeChapter.steps

                            Row {
                                width: parent.width
                                spacing: 12

                                Rectangle {
                                    width: 24
                                    height: 24
                                    radius: 12
                                    color: Theme.accentAlpha(themeBridge.currentTheme, 0.16)
                                    anchors.top: parent.top
                                    anchors.topMargin: 1

                                    Text {
                                        anchors.centerIn: parent
                                        text: (index + 1).toString()
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        color: themeBridge.accentStart
                                    }
                                }

                                Text {
                                    width: parent.width - 36
                                    text: modelData
                                    font.pixelSize: 13
                                    lineHeight: 1.35
                                    color: themeBridge.textPrimary
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }
                }

                // İpuçları ve Kısayollar
                AppCard {
                    width: parent.width
                    padding: 18
                    implicitHeight: tipsCol.implicitHeight + 2 * padding

                    Column {
                        id: tipsCol
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        spacing: 10

                        Row {
                            spacing: 8

                            AppIcon {
                                name: "lightbulb"
                                size: 16
                                color: themeBridge.warning
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: i18nBridge.tr("guide_tips_title", "İpuçları ve Kısayollar")
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                                color: themeBridge.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Repeater {
                            model: guideRoot.activeChapter.tips

                            Row {
                                width: parent.width
                                spacing: 10

                                Rectangle {
                                    width: 6
                                    height: 6
                                    radius: 3
                                    color: themeBridge.warning
                                    anchors.top: parent.top
                                    anchors.topMargin: 7
                                }

                                Text {
                                    width: parent.width - 16
                                    text: modelData
                                    font.pixelSize: 12
                                    lineHeight: 1.35
                                    color: themeBridge.textSecondary
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }
                }

                // Önceki / Sonraki Bölüm Gezinme Çubuğu
                RowLayout {
                    width: parent.width
                    spacing: 12

                    AppButton {
                        text: i18nBridge.tr("guide_prev_chapter", "Önceki Bölüm")
                        iconName: "chevron-left"
                        variant: "secondary"
                        enabled: guideRoot.selectedIndex > 0
                        onClicked: guideRoot.selectChapter(guideRoot.selectedIndex - 1)
                    }

                    Item { Layout.fillWidth: true }

                    Text {
                        text: (guideRoot.selectedIndex + 1) + " / " + guideRoot.chapters.length
                        font.pixelSize: 12
                        color: themeBridge.textMuted
                    }

                    Item { Layout.fillWidth: true }

                    AppButton {
                        text: i18nBridge.tr("guide_next_chapter", "Sonraki Bölüm")
                        iconName: "chevron-right"
                        variant: "secondary"
                        enabled: guideRoot.selectedIndex < guideRoot.chapters.length - 1
                        onClicked: guideRoot.selectChapter(guideRoot.selectedIndex + 1)
                    }
                }
            }
        }
    }

    // Tam boy ekran görüntüsü önizleme penceresi
    GuideLightbox {
        id: lightbox
    }
}
