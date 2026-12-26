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

        Loader {
            id: pageLoader
            anchors.fill: parent
            asynchronous: false
            source: {
                switch (navBridge.currentPage) {
                    case "dashboard": return "views/DashboardView.qml";
                    case "projects": return "views/ProjectsView.qml";
                    case "ideas": return "views/IdeasView.qml";
                    case "tasks": return "views/TasksView.qml";
                    case "memo": return "views/MemoView.qml";
                    case "analytics": return "views/AnalyticsView.qml";
                    case "archive": return "views/ArchiveView.qml";
                    case "info": return "views/InfoView.qml";
                    case "settings": return "views/SettingsView.qml";
                    default: return "views/DashboardView.qml";
                }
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
