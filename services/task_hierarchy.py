"""Görev hiyerarşisi için saf, tek geçişlik (O(N)) hesaplamalar."""
from __future__ import annotations

from domain.enums.task_status import TaskStatus
from domain.enums.task_type import TaskType
from domain.models.task import Task


def depth_map(by_id: dict[int, Task]) -> dict[int, int]:
    """Her görevin köke uzaklığı; ara sonuçlar paylaşıldığı için zincirler bir kez yürünür."""
    depths: dict[int, int] = {}
    for task in by_id.values():
        path: list[Task] = []
        seen: set[int] = set()  # bozuk veride döngü olursa sonsuza kadar yürünmesin
        current: Task | None = task
        while current is not None and current.id not in depths and current.id not in seen:
            seen.add(current.id)
            path.append(current)
            parent_id = current.parent_task_id
            current = by_id.get(parent_id) if parent_id is not None else None
        depth = depths.get(current.id, -1) if current is not None else -1
        for node in reversed(path):
            depth += 1
            depths[node.id] = depth
    return depths


def node_score(task: Task, child_tasks: list[Task], scores: dict[int, float]) -> float:
    """Görevin ilerleme puanı (0..1); alt görevlerin puanları `scores` içinde hazır olmalıdır."""
    if child_tasks:
        return sum(scores.get(child.id, 0.0) for child in child_tasks) / len(child_tasks)
    if task.task_type == TaskType.GROUP.value:
        return 0.0
    if task.status == TaskStatus.DONE.value:
        return 1.0
    if task.checklist_items:
        done_items = sum(1 for item in task.checklist_items if item.is_done)
        return done_items / len(task.checklist_items)
    return 0.0
