"""
Görev tamamlanma analitiği — günlük/haftalık/aylık/yıllık dönem bazlı
istatistik ve grafik verisi üretir.
"""
from __future__ import annotations

import logging
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import func, select

from domain.enums.task_status import TaskStatus
from domain.models.project import Project
from domain.models.task import Task
from infrastructure.database.db_manager import DatabaseManager
from services import analytics_overview

logger = logging.getLogger(__name__)

_MONTHS_TR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def _fmt_daily(key: str) -> str:
    d = date.fromisoformat(key)
    return f"{d.day} {_MONTHS_TR[d.month - 1]}"


def _fmt_weekly(key: str) -> str:
    _, week = key.split("-W")
    return f"{int(week)}.Hafta"  # l10n: data


def _fmt_monthly(key: str) -> str:
    year, month = key.split("-")
    return f"{_MONTHS_TR[int(month) - 1]} {year}"


def _fmt_yearly(key: str) -> str:
    return key


class AnalyticsService:
    """Dönem bazlı görev tamamlanma analitiği üretir."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_analytics(self, period: str, project_id: int | None) -> dict[str, Any]:
        start_dt, all_keys, fmt, label_fn = self._resolve_range(period)
        end_dt = datetime.now(timezone.utc)
        window = analytics_overview.PeriodWindow(start_dt, end_dt, fmt, project_id)
        with self._db.session() as sess:
            completed = analytics_overview.completed_by_period(sess, window)
            created = analytics_overview.created_by_period(sess, window)
            time_series = [(label_fn(k), completed.get(k, 0)) for k in all_keys]
            status_dist = analytics_overview.status_distribution(sess, project_id)
            priority_dist = self._priority_dist(sess, start_dt, end_dt, project_id)
            open_priority_dist = analytics_overview.open_priority_distribution(sess, project_id)
            project_dist = self._project_dist(sess, start_dt, end_dt, project_id)
            total_completed = sum(completed.values())
            kpis = self._kpis(sess, window, time_series, total_completed)
            kpis["completion_rate"] = self._completion_rate(total_completed, status_dist)
            heatmap = analytics_overview.activity_heatmap(sess, project_id, end_dt.date())
        return {
            "flow_series": analytics_overview.flow_series(all_keys, label_fn, created, completed),
            "status_distribution": status_dist,
            "heatmap": heatmap,
            "time_series": time_series,
            "priority_distribution": priority_dist,
            "open_priority_distribution": open_priority_dist,
            "project_distribution": project_dist,
            "kpis": kpis,
            "period": period,
            "project_id": project_id,
        }

    def _resolve_range(self, period: str) -> tuple[datetime, list[str], str, Callable[[str], str]]:
        now = datetime.now(timezone.utc)
        today = now.date()
        if period == "daily":
            start = datetime(today.year, today.month, today.day, tzinfo=timezone.utc) - timedelta(days=29)
            keys = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
            return start, keys, "%Y-%m-%d", _fmt_daily
        if period == "weekly":
            start = now - timedelta(weeks=11)
            keys = self._weekly_keys(today, 12)
            return start, keys, "%Y-W%W", _fmt_weekly
        if period == "monthly":
            start = self._months_ago(today, 11)
            keys = self._monthly_keys(today, 12)
            return start, keys, "%Y-%m", _fmt_monthly
        # yearly (default)
        start = datetime(today.year - 4, 1, 1, tzinfo=timezone.utc)
        keys = [str(today.year - i) for i in range(4, -1, -1)]
        return start, keys, "%Y", _fmt_yearly

    def _priority_dist(
        self, sess: Any, start: datetime, end: datetime, project_id: int | None
    ) -> dict[str, int]:
        stmt = (
            select(Task.priority, func.count(Task.id))
            .where(Task.status == TaskStatus.DONE.value)
            .where(Task.completed_at >= start)
            .where(Task.completed_at <= end)
            .group_by(Task.priority)
        )
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        # Öncelik enum değeri (LOW/MEDIUM/HIGH/CRITICAL) döner; ekranda gösterilecek
        # Türkçe/İngilizce etiket UI katmanında tr() ile üretilir (RULES.md katman ayrımı).
        return {row[0]: row[1] for row in sess.execute(stmt)}

    def _project_dist(
        self, sess: Any, start: datetime, end: datetime, project_id: int | None
    ) -> list[tuple[int, str, int]]:
        stmt = (
            select(Project.id, Project.title, func.count(Task.id).label("cnt"))
            .join(Project, Task.project_id == Project.id)
            .where(Task.status == TaskStatus.DONE.value)
            .where(Task.completed_at >= start)
            .where(Task.completed_at <= end)
            .group_by(Project.id)
            .order_by(func.count(Task.id).desc())
            .limit(12)
        )
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        return [(row.id, row.title, row.cnt) for row in sess.execute(stmt)]

    def _kpis(
        self,
        sess: Any,
        window: analytics_overview.PeriodWindow,
        time_series: list[tuple[str, int]],
        total_completed: int,
    ) -> dict[str, Any]:
        start, end, project_id = window.start, window.end, window.project_id
        avg_days = analytics_overview.avg_completion_days(sess, start, end, project_id)
        best_label, best_count = self._best_period(time_series)
        deltas = analytics_overview.period_deltas(sess, start, end, project_id, total_completed, avg_days)
        return {
            "total_completed": total_completed,
            "streak_days": self._streak_days(sess, project_id),
            "best_period_label": best_label,
            "best_period_count": best_count,
            "avg_completion_days": avg_days,
            **deltas,
        }

    @staticmethod
    def _completion_rate(done: int, status_counts: dict[str, int]) -> float:
        """Dönemde bitenlerin, bunlar ve hâlâ açık görevler toplamına oranı."""
        closed = (TaskStatus.DONE.value, TaskStatus.CANCELLED.value)
        open_count = sum(count for status, count in status_counts.items() if status not in closed)
        total = done + open_count
        return round(done / total * 100, 1) if total else 0.0

    def _streak_days(self, sess: Any, project_id: int | None) -> int:
        stmt = select(func.strftime("%Y-%m-%d", Task.completed_at)).where(
            Task.status == TaskStatus.DONE.value
        ).where(Task.completed_at.is_not(None)).distinct()
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        done_dates = {date.fromisoformat(r[0]) for r in sess.execute(stmt) if r[0]}
        today = datetime.now(timezone.utc).date()
        # Dün görev bitirildiyse bugün henüz bitmese bile seri sıfırlanmasın.
        yesterday = today - timedelta(days=1)
        if today in done_dates:
            current = today
        elif yesterday in done_dates:
            current = yesterday
        else:
            return 0
        streak = 0
        while current in done_dates:
            streak += 1
            current -= timedelta(days=1)
        return streak

    @staticmethod
    def _best_period(time_series: list[tuple[str, int]]) -> tuple[str, int]:
        if not time_series:
            return "—", 0
        label, count = max(time_series, key=lambda x: x[1])
        return label, count

    @staticmethod
    def _weekly_keys(today: date, n: int) -> list[str]:
        keys = []
        for i in range(n - 1, -1, -1):
            d = today - timedelta(weeks=i)
            keys.append(d.strftime("%Y-W%W"))
        return keys

    @staticmethod
    def _monthly_keys(today: date, n: int) -> list[str]:
        keys = []
        year, month = today.year, today.month
        for i in range(n - 1, -1, -1):
            m = month - i
            y = year
            while m <= 0:
                m += 12
                y -= 1
            keys.append(f"{y}-{m:02d}")
        return keys

    @staticmethod
    def _months_ago(today: date, n: int) -> datetime:
        month = today.month - n
        year = today.year
        while month <= 0:
            month += 12
            year -= 1
        day = min(today.day, monthrange(year, month)[1])
        return datetime(year, month, day, tzinfo=timezone.utc)
