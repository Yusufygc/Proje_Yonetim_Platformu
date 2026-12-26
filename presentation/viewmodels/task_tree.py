"""WBS ağacı üzerinde tek geçişlik (O(N)), özyinelemesiz hesaplamalar."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from domain.models.task import Task

ChildrenMap = dict[int | None, list[Task]]


@dataclass(frozen=True)
class TreeFacts:
    """Alt ağaca bağlı, görev kimliği bazında önceden hesaplanmış bilgiler."""

    all_done: set[int]  # kendisi ve tüm alt görevleri DONE olanlar
    matching: set[int]  # filtreye kendisi uyanlar
    with_matching_descendant: set[int]  # alt görevlerinden en az biri uyanlar


def build_children_map(tasks: list[Task]) -> ChildrenMap:
    """Görevleri üst görev kimliğine göre, kardeş sırasıyla gruplar."""
    children: ChildrenMap = {}
    for task in tasks:
        children.setdefault(task.parent_task_id, []).append(task)
    for siblings in children.values():
        siblings.sort(key=lambda t: (t.order_index, t.id))
    return children


def _bottom_up(roots: list[Task], children: ChildrenMap) -> list[Task]:
    """Köklerden erişilen görevleri, her alt görev üstünden önce gelecek sırayla döndürür."""
    order: list[Task] = []
    stack = list(roots)
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(children.get(node.id, []))
    order.reverse()
    return order


def compute_tree_facts(children: ChildrenMap, matches: Callable[[Task], bool]) -> TreeFacts:
    """Kök görevlerden başlayarak her görevi yalnızca bir kez değerlendirir."""
    facts = TreeFacts(set(), set(), set())
    for node in _bottom_up(children.get(None, []), children):
        below = children.get(node.id, [])
        if matches(node):
            facts.matching.add(node.id)
        if node.status == "DONE" and all(c.id in facts.all_done for c in below):
            facts.all_done.add(node.id)
        if any(c.id in facts.matching or c.id in facts.with_matching_descendant for c in below):
            facts.with_matching_descendant.add(node.id)
    return facts


def is_subtree_all_done(node: Task, children: ChildrenMap) -> bool:
    """Görevin kendisi ve tüm alt görevleri tamamlandıysa True."""
    return all(t.status == "DONE" for t in _bottom_up([node], children))
