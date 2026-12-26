import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "../components"
import "analytics"

ScrollView {
    id: analyticsViewRoot
    anchors.fill: parent
    contentWidth: availableWidth
    clip: true

    ScrollBar.vertical: AppScrollBar { }

    // Sayfa gizliyken görev değişiklikleri sorgu çalıştırmaz; görünür olunca yenilenir.
    Component.onCompleted: if (analyticsViewModel) analyticsViewModel.setActive(visible)
    onVisibleChanged: if (analyticsViewModel) analyticsViewModel.setActive(visible)

    Column {
        width: parent.width
        padding: 24
        spacing: 20

        // ── Başlık ve Filtreler ─────────────────────────────────────────────
        Row {
            width: parent.width - 48
            spacing: 16

            Column {
                spacing: 4
                Text {
                    text: i18nBridge.tr("analytics_title", "Analitik & Metrikler")
                    font.pixelSize: 22
                    font.weight: Font.Bold
                    color: themeBridge.textPrimary
                }
                Text {
                    text: i18nBridge.tr("analytics_subtitle", "Tamamlanan görevlerin ve projelerin performans analizi")
                    font.pixelSize: 13
                    color: themeBridge.textSecondary
                }
            }
        }

        // Dönem butonları solda, proje filtresi aynı satırda en sağda
        RowLayout {
            width: parent.width - 48
            spacing: 12

            Row {
                spacing: 6

                Repeater {
                    model: [
                        { key: "daily", label: i18nBridge.tr("analytics_period_daily", "Günlük") },
                        { key: "weekly", label: i18nBridge.tr("analytics_period_weekly", "Haftalık") },
                        { key: "monthly", label: i18nBridge.tr("analytics_period_monthly", "Aylık") },
                        { key: "yearly", label: i18nBridge.tr("analytics_period_yearly", "Yıllık") }
                    ]

                    AppButton {
                        text: modelData.label
                        variant: analyticsViewModel.period === modelData.key ? "primary" : "secondary"
                        onClicked: analyticsViewModel.setPeriod(modelData.key)
                    }
                }
            }

            Item { Layout.fillWidth: true }

            ProjectFilter {
                Layout.preferredWidth: 240
                Layout.preferredHeight: 36
            }
        }

        // ── KPI Kartları ───────────────────────────────────────────────────
        Row {
            width: parent.width - 48
            spacing: 12

            KpiCard {
                width: (parent.width - 48) / 5
                label: i18nBridge.tr("analytics_kpi_total_completed", "Tamamlanan")
                value: analyticsViewModel.kpis.totalCompleted.toString()
                description: i18nBridge.tr("analytics_kpi_total_completed_desc", "Dönemde biten")
                deltaText: analyticsViewModel.kpis.hasCompletedDelta
                    ? ((analyticsViewModel.kpis.completedDelta > 0 ? "+" : "") + analyticsViewModel.kpis.completedDelta)
                    : ""
                deltaColor: analyticsViewModel.kpis.completedDelta > 0 ? themeBridge.success : themeBridge.warning
            }
            KpiCard {
                width: (parent.width - 48) / 5
                label: i18nBridge.tr("analytics_kpi_completion_rate", "Oran %")
                value: analyticsViewModel.kpis.completionRate.toFixed(1) + " %"
                description: i18nBridge.tr("analytics_kpi_completion_rate_desc", "Biten / Toplam")
                valueColor: themeBridge.success
            }
            KpiCard {
                width: (parent.width - 48) / 5
                label: i18nBridge.tr("analytics_kpi_streak_days", "Seri (Gün)")
                value: analyticsViewModel.kpis.streakDays.toString()
                description: i18nBridge.tr("analytics_kpi_streak_days_desc", "Aktif gün")
                valueColor: themeBridge.warning
            }
            KpiCard {
                width: (parent.width - 48) / 5
                label: i18nBridge.tr("analytics_kpi_avg_days", "Ort. Süre")
                value: analyticsViewModel.kpis.avgCompletionDays.toFixed(1) + " " + i18nBridge.tr("analytics_unit_days", "gün")
                description: i18nBridge.tr("analytics_kpi_avg_days_desc", "Oluşturmadan bitene")
                deltaText: analyticsViewModel.kpis.hasAvgDaysDelta
                    ? ((analyticsViewModel.kpis.avgDaysDelta > 0 ? "+" : "") + analyticsViewModel.kpis.avgDaysDelta.toFixed(1) + " " + i18nBridge.tr("analytics_unit_days", "gün"))
                    : ""
                deltaColor: analyticsViewModel.kpis.avgDaysDelta < 0 ? themeBridge.success : themeBridge.warning
            }
            KpiCard {
                width: (parent.width - 48) / 5
                label: i18nBridge.tr("analytics_kpi_best_period", "En İyi Dönem")
                value: analyticsViewModel.kpis.bestPeriodLabel
                description: "(" + analyticsViewModel.kpis.bestPeriodCount + " " + i18nBridge.tr("analytics_tasks_unit", "görev") + ")"
                valueColor: themeBridge.textPrimary
                valueSize: 16
            }
        }

        // ── Birleşik Trend Grafiği (Akış / Tamamlanan) ──────────────────────
        TrendChart {
            width: parent.width - 48
        }

        // ── Aktivite ısı haritası ve durum halkası ──────────────────────────
        Row {
            width: parent.width - 48
            spacing: 16

            ActivityHeatmap {
                width: (parent.width - 16) * 0.58
            }

            StatusDonut {
                width: (parent.width - 16) * 0.42
            }
        }

        // ── Alt Grafikler: Öncelik ve Proje Dağılımı ────────────────────────
        Row {
            width: parent.width - 48
            spacing: 16

            PriorityDistributionCard {
                width: (parent.width - 16) / 2
            }

            ProjectDistributionCard {
                width: (parent.width - 16) / 2
            }
        }
    }
}
