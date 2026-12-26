.pragma library

// Kullanma Kılavuzu bölüm içerikleri; tüm metinler i18nBridge.tr üzerinden çözülür.
function buildChapters(i18n) {
    return [
        {
            id: "start",
            icon: "book-open",
            title: i18n.tr("guide_ch_start_title", "Hızlı Başlangıç"),
            summary: i18n.tr("guide_ch_start_summary", ""),
            targetPage: "dashboard",
            image: "dashboard.png",
            caption: i18n.tr("guide_ch_start_caption", ""),
            steps: [
                i18n.tr("guide_ch_start_step_1", ""),
                i18n.tr("guide_ch_start_step_2", ""),
                i18n.tr("guide_ch_start_step_3", ""),
                i18n.tr("guide_ch_start_step_4", "")
            ],
            tips: [
                i18n.tr("guide_ch_start_tip_1", ""),
                i18n.tr("guide_ch_start_tip_2", "")
            ]
        },
        {
            id: "dashboard",
            icon: "house",
            title: i18n.tr("guide_ch_dashboard_title", "Ana Panel"),
            summary: i18n.tr("guide_ch_dashboard_summary", ""),
            targetPage: "dashboard",
            image: "dashboard.png",
            caption: i18n.tr("guide_ch_dashboard_caption", ""),
            steps: [
                i18n.tr("guide_ch_dashboard_step_1", ""),
                i18n.tr("guide_ch_dashboard_step_2", ""),
                i18n.tr("guide_ch_dashboard_step_3", ""),
                i18n.tr("guide_ch_dashboard_step_4", "")
            ],
            tips: [
                i18n.tr("guide_ch_dashboard_tip_1", ""),
                i18n.tr("guide_ch_dashboard_tip_2", "")
            ]
        },
        {
            id: "projects",
            icon: "folder",
            title: i18n.tr("guide_ch_projects_title", "Projeler"),
            summary: i18n.tr("guide_ch_projects_summary", ""),
            targetPage: "projects",
            image: "projects.png",
            caption: i18n.tr("guide_ch_projects_caption", ""),
            steps: [
                i18n.tr("guide_ch_projects_step_1", ""),
                i18n.tr("guide_ch_projects_step_2", ""),
                i18n.tr("guide_ch_projects_step_3", ""),
                i18n.tr("guide_ch_projects_step_4", "")
            ],
            tips: [
                i18n.tr("guide_ch_projects_tip_1", ""),
                i18n.tr("guide_ch_projects_tip_2", "")
            ]
        },
        {
            id: "tasks",
            icon: "square-check",
            title: i18n.tr("guide_ch_tasks_title", "Görevler (WBS)"),
            summary: i18n.tr("guide_ch_tasks_summary", ""),
            targetPage: "tasks",
            image: "tasks.png",
            caption: i18n.tr("guide_ch_tasks_caption", ""),
            steps: [
                i18n.tr("guide_ch_tasks_step_1", ""),
                i18n.tr("guide_ch_tasks_step_2", ""),
                i18n.tr("guide_ch_tasks_step_3", ""),
                i18n.tr("guide_ch_tasks_step_4", ""),
                i18n.tr("guide_ch_tasks_step_5", "")
            ],
            tips: [
                i18n.tr("guide_ch_tasks_tip_1", ""),
                i18n.tr("guide_ch_tasks_tip_2", ""),
                i18n.tr("guide_ch_tasks_tip_3", "")
            ]
        },
        {
            id: "ideas",
            icon: "lightbulb",
            title: i18n.tr("guide_ch_ideas_title", "Fikir Havuzu"),
            summary: i18n.tr("guide_ch_ideas_summary", ""),
            targetPage: "ideas",
            image: "ideas.png",
            caption: i18n.tr("guide_ch_ideas_caption", ""),
            steps: [
                i18n.tr("guide_ch_ideas_step_1", ""),
                i18n.tr("guide_ch_ideas_step_2", ""),
                i18n.tr("guide_ch_ideas_step_3", "")
            ],
            tips: [
                i18n.tr("guide_ch_ideas_tip_1", ""),
                i18n.tr("guide_ch_ideas_tip_2", "")
            ]
        },
        {
            id: "memo",
            icon: "note-sticky",
            title: i18n.tr("guide_ch_memo_title", "Notlarım"),
            summary: i18n.tr("guide_ch_memo_summary", ""),
            targetPage: "memo",
            image: "memo.png",
            caption: i18n.tr("guide_ch_memo_caption", ""),
            steps: [
                i18n.tr("guide_ch_memo_step_1", ""),
                i18n.tr("guide_ch_memo_step_2", ""),
                i18n.tr("guide_ch_memo_step_3", "")
            ],
            tips: [
                i18n.tr("guide_ch_memo_tip_1", ""),
                i18n.tr("guide_ch_memo_tip_2", "")
            ]
        },
        {
            id: "analytics",
            icon: "chart-bar",
            title: i18n.tr("guide_ch_analytics_title", "Analitik"),
            summary: i18n.tr("guide_ch_analytics_summary", ""),
            targetPage: "analytics",
            image: "analytics.png",
            caption: i18n.tr("guide_ch_analytics_caption", ""),
            steps: [
                i18n.tr("guide_ch_analytics_step_1", ""),
                i18n.tr("guide_ch_analytics_step_2", ""),
                i18n.tr("guide_ch_analytics_step_3", ""),
                i18n.tr("guide_ch_analytics_step_4", ""),
                i18n.tr("guide_ch_analytics_step_5", "")
            ],
            tips: [
                i18n.tr("guide_ch_analytics_tip_1", ""),
                i18n.tr("guide_ch_analytics_tip_2", "")
            ]
        },
        {
            id: "search",
            icon: "search",
            title: i18n.tr("guide_ch_search_title", "Komut Paleti"),
            summary: i18n.tr("guide_ch_search_summary", ""),
            targetPage: "",
            image: "search_palette.png",
            caption: i18n.tr("guide_ch_search_caption", ""),
            steps: [
                i18n.tr("guide_ch_search_step_1", ""),
                i18n.tr("guide_ch_search_step_2", ""),
                i18n.tr("guide_ch_search_step_3", ""),
                i18n.tr("guide_ch_search_step_4", "")
            ],
            tips: [
                i18n.tr("guide_ch_search_tip_1", ""),
                i18n.tr("guide_ch_search_tip_2", "")
            ]
        },
        {
            id: "settings",
            icon: "settings",
            title: i18n.tr("guide_ch_settings_title", "Ayarlar & Veri"),
            summary: i18n.tr("guide_ch_settings_summary", ""),
            targetPage: "settings",
            image: "settings.png",
            caption: i18n.tr("guide_ch_settings_caption", ""),
            steps: [
                i18n.tr("guide_ch_settings_step_1", ""),
                i18n.tr("guide_ch_settings_step_2", ""),
                i18n.tr("guide_ch_settings_step_3", "")
            ],
            tips: [
                i18n.tr("guide_ch_settings_tip_1", ""),
                i18n.tr("guide_ch_settings_tip_2", "")
            ]
        }
    ];
}
