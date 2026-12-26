"""Görev ve checklist öğesi veri erişim katmanı."""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import Float, Select, Subquery, case, cast, func, literal, select
from sqlalchemy.orm import selectinload

from domain.enums.task_status import TaskStatus
from domain.enums.task_type import TaskType
from domain.models.checklist_item import ChecklistItem
from domain.models.task import Task
from infrastructure.repositories.base_repository import ProjectScopedRepository


class TaskRepository(ProjectScopedRepository[Task]):
    """Task ve ChecklistItem kayıtları üzerinde CRUD işlemlerini yönetir."""

    model = Task

    def _query_options(self) -> tuple[Any, ...]:
        # Checklist ilerleme hesabı görevle birlikte tüketilir; N+1 önlenir.
        return (selectinload(Task.checklist_items),)

    def _project_order(self) -> tuple[Any, ...]:
        # Kök görevler önce, ardından parent ve sıra indeksine göre WBS düzeni.
        return (Task.parent_task_id.is_not(None), Task.parent_task_id, Task.order_index, Task.id)

    def next_order_index(self, project_id: int, parent_task_id: Optional[int]) -> int:
        """Aynı proje + aynı üst görev (kardeş grubu) içindeki bir sonraki sıra değeri.

        Tamamlanan görev kardeş grubunun sonuna (WBS'te en alta) alınırken
        kullanılır (bkz. TaskService._apply_status_side_effects).
        """
        with self._db.session() as sess:
            stmt = select(func.coalesce(func.max(Task.order_index), -1) + 1).where(
                Task.project_id == project_id
            )
            stmt = (
                stmt.where(Task.parent_task_id.is_(None))
                if parent_task_id is None
                else stmt.where(Task.parent_task_id == parent_task_id)
            )
            return int(sess.scalar(stmt) or 0)

    def first_order_index(self, project_id: int, parent_task_id: Optional[int]) -> int:
        """Aynı proje + aynı üst görev (kardeş grubu) içindeki bir önceki sıra değeri.

        Yeni görev kardeş grubunun BAŞINA eklensin diye kullanılır
        (bkz. TaskService.create_task) — WBS ağacında en üste çıkar.
        """
        with self._db.session() as sess:
            stmt = select(func.coalesce(func.min(Task.order_index), 1) - 1).where(
                Task.project_id == project_id
            )
            stmt = (
                stmt.where(Task.parent_task_id.is_(None))
                if parent_task_id is None
                else stmt.where(Task.parent_task_id == parent_task_id)
            )
            return int(sess.scalar(stmt) or 0)

    def has_tasks(self, project_id: int) -> bool:
        """Projede en az bir görev var mı; görevleri yüklemeden tek satırla yanıtlar."""
        with self._db.session() as sess:
            stmt = select(Task.id).where(Task.project_id == project_id).limit(1)
            return sess.scalar(stmt) is not None

    # ── Checklist işlemleri ──────────────────────────────────────────────────

    def add_checklist_item(self, item: ChecklistItem) -> ChecklistItem:
        with self._db.session() as sess:
            sess.add(item)
            return self._detach(sess, item)

    def get_checklist_item(self, item_id: int) -> Optional[ChecklistItem]:
        with self._db.session() as sess:
            return sess.get(ChecklistItem, item_id)

    def get_task_for_checklist_item(self, item_id: int) -> Optional[Task]:
        with self._db.session() as sess:
            item = sess.get(ChecklistItem, item_id)
            if item is None:
                return None
            return sess.get(Task, item.task_id)

    def update_checklist_item(self, item: ChecklistItem) -> ChecklistItem:
        with self._db.session() as sess:
            merged = sess.merge(item)
            return self._detach(sess, merged)

    def delete_checklist_item(self, item_id: int) -> None:
        with self._db.session() as sess:
            item = sess.get(ChecklistItem, item_id)
            if item:
                sess.delete(item)

    def calculate_progress_percent(self, project_id: int) -> int:
        """
        Yaprak task'ların tamamlanma yüzdesini tek SQL sorgusuyla hesaplar.
        GROUP tipindeki ve alt task'ı olan (parent) task'lar hesaba katılmaz.
        Checklist içeren task'larda tamamlanan madde oranı skor olarak kullanılır.
        """
        with self._db.session() as sess:
            row = sess.execute(self._leaf_progress_statement(project_id)).one()
        total: int = row.total
        score_sum: float | None = row.score_sum
        if not total or score_sum is None:
            return 0
        return round((score_sum / total) * 100)

    @staticmethod
    def _leaf_progress_statement(project_id: int) -> Select[Any]:
        """Yaprak görev sayısını ve skor toplamını (DONE=1.0, checklist oranı, aksi 0.0) veren sorgu."""
        # Başka task'ların parent'ı olan task id'leri — bunlar yaprak değil
        parent_ids = (
            select(Task.parent_task_id)
            .where(Task.project_id == project_id)
            .where(Task.parent_task_id.is_not(None))
        )
        ci_total, ci_done = TaskRepository._checklist_count_subqueries(project_id)
        return (
            select(
                func.count().label("total"),
                func.sum(TaskRepository._leaf_score(ci_total, ci_done)).label("score_sum"),
            )
            .outerjoin(ci_total, ci_total.c.task_id == Task.id)
            .outerjoin(ci_done, ci_done.c.task_id == Task.id)
            .where(Task.project_id == project_id)
            .where(Task.task_type != TaskType.GROUP.value)
            .where(Task.id.not_in(parent_ids))
        )

    @staticmethod
    def _checklist_count_subqueries(project_id: int) -> tuple[Subquery, Subquery]:
        """Projenin görevleri için toplam ve tamamlanan checklist sayılarını veren iki alt sorgu."""

        def _counts(label: str) -> Select[Any]:
            return (
                select(ChecklistItem.task_id, func.count().label(label))
                .join(Task, ChecklistItem.task_id == Task.id)
                .where(Task.project_id == project_id)
                .group_by(ChecklistItem.task_id)
            )

        total = _counts("total").subquery("ci_total")
        done = _counts("done").where(ChecklistItem.is_done.is_(True)).subquery("ci_done")
        return total, done

    @staticmethod
    def _leaf_score(ci_total: Subquery, ci_done: Subquery) -> Any:
        """Yaprak görevin skoru: DONE ise 1.0, checklist varsa tamamlanma oranı, aksi halde 0.0."""
        return case(
            (Task.status == TaskStatus.DONE.value, literal(1.0)),
            (
                ci_total.c.total > 0,
                cast(func.coalesce(ci_done.c.done, 0), Float) / cast(ci_total.c.total, Float),
            ),
            else_=literal(0.0),
        )
