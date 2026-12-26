"""Görev durumu değişikliği ve silme işlemleri için geri alma (undo) yardımcıları."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from domain.models.task import Task

if TYPE_CHECKING:
    from controllers.task_controller import TaskController


@dataclass(frozen=True)
class TaskSnapshot:
    """Silinen bir görevin geri yükleme için gerekli alan görüntüsü."""

    old_id: int
    old_parent_id: int | None
    project_id: int
    title: str
    description: str | None
    status: str
    priority: str
    task_type: str
    blocked_reason: str | None
    order_index: int
    completed_at: datetime | None
    checklist: tuple[tuple[str, bool], ...]


def _make_snapshot(task: Task) -> TaskSnapshot:
    ordered = sorted(task.checklist_items or [], key=lambda c: (c.order_index or 0, c.id or 0))
    checklist = tuple((c.text, bool(c.is_done)) for c in ordered if c.text.strip())
    return TaskSnapshot(
        old_id=task.id,
        old_parent_id=task.parent_task_id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        task_type=task.task_type,
        blocked_reason=task.blocked_reason,
        order_index=task.order_index,
        completed_at=task.completed_at,
        checklist=checklist,
    )


def snapshot_task_subtree(tasks: list[Task], root_id: int) -> list[TaskSnapshot]:
    """Kök görev ve tüm alt soyunu üstten alta (BFS) görüntü listesi olarak toplar."""
    by_id = {task.id: task for task in tasks}
    root = by_id.get(root_id)
    if root is None:
        return []
    children_map: dict[int, list[Task]] = {}
    for task in tasks:
        if task.parent_task_id is not None:
            children_map.setdefault(task.parent_task_id, []).append(task)
    for group in children_map.values():
        group.sort(key=lambda item: (item.order_index, item.id))

    result: list[TaskSnapshot] = []
    queue: deque[Task] = deque([root])
    while queue:
        current = queue.popleft()
        result.append(_make_snapshot(current))
        queue.extend(children_map.get(current.id, []))
    return result


def restore_task_subtree(controller: TaskController, snapshots: list[TaskSnapshot]) -> bool:
    """Alınan görev ağacı görüntüsünü ebeveyn ilişkileri ve checklist ile geri oluşturur."""
    if not snapshots:
        return False
    id_map: dict[int, int] = {}
    for snap in snapshots:
        parent_id = id_map.get(snap.old_parent_id) if snap.old_parent_id is not None else None
        created = controller.create_task(
            snap.project_id,
            snap.title,
            parent_task_id=parent_id,
            description=snap.description,
            status=snap.status,
            priority=snap.priority,
            task_type=snap.task_type,
            blocked_reason=snap.blocked_reason,
            order_index=snap.order_index,
            completed_at=snap.completed_at,
        )
        if created is None:
            return False
        id_map[snap.old_id] = created.id
        _restore_checklist(controller, created.id, snap.checklist)
    return True


def _restore_checklist(
    controller: TaskController, task_id: int, checklist: tuple[tuple[str, bool], ...]
) -> None:
    for text, is_done in checklist:
        item = controller.add_checklist_item(task_id, text)
        if item is not None and is_done:
            controller.toggle_checklist_item(item.id, task_id)


def restore_task_status(
    controller: TaskController,
    task_id: int,
    prev_status: str,
    prev_order_index: int,
    prev_blocked_reason: str | None,
) -> bool:
    """Durum değişikliği öncesindeki durum, sıra ve engel nedenini geri yazar."""
    return controller.update_task(
        task_id,
        status=prev_status,
        order_index=prev_order_index,
        blocked_reason=prev_blocked_reason,
    )
