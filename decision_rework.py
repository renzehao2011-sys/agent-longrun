"""Plan rework when the user overrides a DecisionRecord recommendation."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from decision_gate import DecisionRecord
from plan_state import Plan, validate_plan


@dataclass(frozen=True)
class ReworkOutcome:
    plan: Plan
    affected_tasks: tuple[str, ...] = ()
    affected_files: tuple[str, ...] = ()
    scope: str = ""
    reason: str = ""


def _downstream(plan: Plan, direct: set[str]) -> set[str]:
    affected = set(direct)
    changed = True
    while changed:
        changed = False
        for task in plan.tasks:
            if task.id in affected:
                continue
            if any(dep in affected for dep in (*task.hard_deps, *task.soft_deps)):
                affected.add(task.id)
                changed = True
    return affected


def apply_decision_rework(plan: Plan, decision: DecisionRecord,
                          chosen_option: str) -> ReworkOutcome:
    """Mark affected/done tasks and their downstream tasks pending again."""
    if chosen_option == decision.recommendation:
        return ReworkOutcome(plan=plan)
    estimate = decision.rework.get(chosen_option)
    entries = list(decision.affected)
    if estimate is not None:
        entries.extend(estimate.affected)
    entries.extend(
        task.id for task in plan.tasks
        if decision.id in task.assumes
    )
    task_ids = {task.id for task in plan.tasks}
    direct = {entry for entry in entries if entry in task_ids}
    files = tuple(dict.fromkeys(
        entry for entry in entries if entry not in task_ids))
    affected = _downstream(plan, direct)
    if not affected:
        return ReworkOutcome(
            plan=plan, affected_files=files,
            scope=estimate.scope if estimate else "",
            reason=estimate.reason if estimate else "",
        )
    tasks = tuple(
        replace(task, status="pending", evidence=())
        if task.id in affected else task
        for task in plan.tasks
    )
    now = plan.now
    if not now or now in affected:
        now = next(task.id for task in plan.tasks if task.id in affected)
    next_ids = tuple(task_id for task_id in plan.next
                     if task_id not in affected)
    blocked = tuple(task_id for task_id in plan.blocked
                    if task_id not in affected)
    parked = tuple(task_id for task_id in plan.parked
                   if task_id not in affected)
    updated = replace(
        plan, tasks=tasks, now=now, next=next_ids,
        blocked=blocked, parked=parked,
    )
    validate_plan(updated)
    return ReworkOutcome(
        plan=updated,
        affected_tasks=tuple(task.id for task in plan.tasks
                             if task.id in affected),
        affected_files=files,
        scope=estimate.scope if estimate else "",
        reason=estimate.reason if estimate else "",
    )


def apply_requirement_rework(plan: Plan,
                             requirement_id: str) -> ReworkOutcome:
    """Mark tasks that cite a changed requirement, and their dependants."""
    direct = {
        task.id for task in plan.tasks
        if requirement_id in task.requirement_refs
    }
    affected = _downstream(plan, direct)
    if not affected:
        return ReworkOutcome(plan=plan)
    tasks = tuple(
        replace(task, status="pending", evidence=())
        if task.id in affected else task
        for task in plan.tasks
    )
    now = plan.now
    if not now or now in affected:
        now = next(task.id for task in plan.tasks if task.id in affected)
    updated = replace(
        plan, tasks=tasks, now=now,
        next=tuple(item for item in plan.next if item not in affected),
        blocked=tuple(item for item in plan.blocked if item not in affected),
        parked=tuple(item for item in plan.parked if item not in affected),
    )
    validate_plan(updated)
    return ReworkOutcome(
        plan=updated,
        affected_tasks=tuple(task.id for task in plan.tasks
                             if task.id in affected),
        reason=f"requirement changed: {requirement_id}",
    )
