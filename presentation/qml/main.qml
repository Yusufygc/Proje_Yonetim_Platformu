import QtQuick 2.15
import QtQuick.Window 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

import "shell"
import "components"
import "dialogs"

ApplicationWindow {
    id: appWindow

    visible: true
    // Başlangıç boyutu sabit; konum ve boyutu presentation/window_geometry.py belirler.
    // x/y/width/height için Screen'e bağlı binding KULLANILMAZ: pencere büyütülünce binding yeniden
    // hesaplanıp pencereyi kaydırır ve başlık çubuğunu ekranın dışına iter.
    width: 1280
    height: 800
    minimumWidth: Math.min(800, Math.floor(Screen.width * 0.75))
    minimumHeight: Math.min(520, Math.floor(Screen.height * 0.75))

    title: i18nBridge.tr("app_name", "Proje Takip Platformu")
    color: themeBridge.background

    // Genişlik < 1100 olduğunda sidebar otomatik daralır; 3 sütunlu ekranlara alan açılır
    onWidthChanged: {
        if (width < 1100 && !navBridge.sidebarCollapsed) {
            navBridge.setSidebarCollapsed(true);
        }
    }

    // Ziyaret edilen sayfalar bellekte tutulur; sonraki geçişler yalnızca görünürlük değiştirir.
    readonly property var pageSources: ({
        "dashboard": "views/DashboardView.qml",
        "projects": "views/ProjectsView.qml",
        "ideas": "views/IdeasView.qml",
        "tasks": "views/TasksView.qml",
        "memo": "views/MemoView.qml",
        "analytics": "views/AnalyticsView.qml",
        "archive": "views/ArchiveView.qml",
        "guide": "views/GuideView.qml",
        "info": "views/InfoView.qml",
        "settings": "views/SettingsView.qml"
    })
    readonly property string activePage: pageSources.hasOwnProperty(navBridge.currentPage)
        ? navBridge.currentPage : "dashboard"
    property var visitedPages: ({ "dashboard": true })

    function markVisited(page) {
        if (visitedPages[page] === true) return
        // Bağların tetiklenmesi için yeni nesne atanır.
        var next = Object.assign({}, visitedPages)
        next[page] = true
        visitedPages = next
    }

    // i18nBridge.tr() bağları dil değişiminde güncellenmez; sayfalar yeniden kurulur.
    function rebuildPages() {
        visitedPages = ({})
        markVisited(activePage)
    }

    onActivePageChanged: {
        if (voiceBridge && voiceBridge.isListening) {
            voiceBridge.stopListening();
        }
        if (visitedPages[activePage] !== true) {
            Qt.callLater(function() { appWindow.markVisited(appWindow.activePage); });
        }
    }
    Component.onCompleted: markVisited(activePage)

    Connections {
        target: i18nBridge
        function onLanguageChanged() { Qt.callLater(appWindow.rebuildPages) }
    }

    // Kısayollar: Ctrl+F, Ctrl+K, Ctrl+N
    Shortcut {
        sequence: "Ctrl+F"
        onActivated: navBridge.openSearch()
    }

    Shortcut {
        sequence: "Ctrl+K"
        onActivated: navBridge.openSearch()
    }

    Shortcut {
        sequence: "Ctrl+N"
        onActivated: navBridge.createNewProject()
    }

    // Sol Sidebar
    Sidebar {
        id: mainSidebar
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        z: 10
    }

    // Sağ İçerik Bölümü (Dinamik Sayfa)
    Item {
        anchors.left: mainSidebar.right
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        clip: true

        Repeater {
            model: Object.keys(appWindow.pageSources)

            Loader {
                required property string modelData
                objectName: "pageLoader_" + modelData
                anchors.fill: parent
                asynchronous: false
                active: appWindow.visitedPages[modelData] === true
                visible: appWindow.activePage === modelData
                source: appWindow.pageSources[modelData]
            }
        }
    }

    // Toast Bildirim Bileşeni
    ToastNotification {
        anchors.horizontalCenter: parent.horizontalCenter
        z: 999
    }

    // Küresel Hızlı Arama Modalı (Ctrl+K / Ctrl+F)
    GlobalSearchModal {
        anchors.fill: parent
    }

    // Yeni sürüm bildirimi
    UpdateDialog { }
}
