"""O2 dependency DAG validation, readiness, and model-proposed reorders.

Hard dependencies block readiness until evidence says the dependency is done;
soft dependencies only affect ordering. A model can only propose soft-dep
changes and a new ``next`` order. Proposals require a reason and evidence,
must keep the graph acyclic and ready, and are debounced per step.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Mapping

from plan_state import Plan, PlanStore, Task, validate_plan

EvidenceCheck = Callable[[Task], bool]


class DagCycleError(ValueError):
    """Task dependency graph has a cycle."""


class ReplanRejected(ValueError):
    """A model proposal failed scheduler/dependency/debounce checks."""


@dataclass(frozen=True)
class Readiness:
    ready: tuple[str, ...]
    waiting: Mapping[str, tuple[str, ...]]


@dataclass(frozen=True)
class SoftDepChange:
    task: str
    add: tuple[str, ...] = ()
    remove: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReplanProposal:
    actor: str
    reason: str
    evidence: tuple[str, ...]
    next: tuple[str, ...] | None = None
    soft_changes: tuple[SoftDepChange, ...] = ()


@dataclass
class ReplanGate:
    """Per-step debounce and new-evidence gate for model reorders."""

    min_interval: int = 1
    last_step: int | None = None
    last_evidence: tuple[str, ...] = ()

    def check(self, step: int, evidence: tuple[str, ...]) -> None:
        if not evidence:
            raise ReplanRejected("proposal 缺 evidence")
        if self.last_step is not None:
            if step - self.last_step < self.min_interval:
                raise ReplanRejected("重排太频繁（debounce）")
            if not set(evidence) - set(self.last_evidence):
                raise ReplanRejected("没有新 evidence，不能重排")

    def record(self, step: int, evidence: tuple[str, ...]) -> None:
        self.last_step = step
        self.last_evidence = tuple(evidence)


def default_evidence_ok(task: Task) -> bool:
    """A task is evidence-done only if marked done and has evidence."""
    return task.status == "done" and bool(task.evidence)


def _deps(task: Task) -> tuple[str, ...]:
    return (*task.hard_deps, *task.soft_deps)


def validate_dag(plan: Plan) -> Plan:
    """O1 validates references; O2 rejects cycles in hard+soft dependencies."""
    validate_plan(plan)
    task_map = {task.id: task for task in plan.tasks}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str) -> None:
        if task_id in visited:
            return
        if task_id in visiting:
            raise DagCycleError(f"依赖图有环：{task_id}")
        visiting.add(task_id)
        for dep in _deps(task_map[task_id]):
            if dep in task_map:
                visit(dep)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in sorted(task_map):
        visit(task_id)
    return plan


def readiness(plan: Plan, *,
              evidence_ok: EvidenceCheck = default_evidence_ok) -> Readiness:
    """Compute ready pending tasks; hard deps need evidence, soft deps sort."""
    validate_dag(plan)
    task_map = {task.id: task for task in plan.tasks}
    ready: list[str] = []
    waiting: dict[str, tuple[str, ...]] = {}
    for task in plan.tasks:
        if task.status != "pending":
            continue
        missing = tuple(
            dep for dep in task.hard_deps
            if not evidence_ok(task_map[dep])
        )
        if missing:
            waiting[task.id] = missing
        else:
            ready.append(task.id)

    preferred = [task_id for task_id in plan.next if task_id in ready]
    preferred_set = set(preferred)
    others = [task_id for task_id in ready if task_id not in preferred_set]

    def soft_key(task_id: str) -> tuple[int, str]:
        task = task_map[task_id]
        unresolved_soft = sum(
            1 for dep in task.soft_deps if not evidence_ok(task_map[dep]))
        return unresolved_soft, task_id

    ordered = tuple(preferred + sorted(others, key=soft_key))
    return Readiness(ready=ordered, waiting=waiting)


def _with_soft_changes(plan: Plan, changes: tuple[SoftDepChange, ...]) -> Plan:
    task_map = {task.id: task for task in plan.tasks}
    for change in changes:
        if change.task not in task_map:
            raise ReplanRejected(f"soft_changes 指向不存在任务 {change.task}")
        for dep in (*change.add, *change.remove):
            if dep not in task_map:
                raise ReplanRejected(f"soft 依赖不存在 {dep}")
        task = task_map[change.task]
        soft = (set(task.soft_deps) | set(change.add)) - set(change.remove)
        if change.task in soft:
            raise ReplanRejected("任务不能软依赖自己")
        task_map[change.task] = replace(task, soft_deps=tuple(sorted(soft)))
    return replace(plan, tasks=tuple(task_map[t.id] for t in plan.tasks))


def _proposal_data(proposal: ReplanProposal, step: int) -> dict:
    return {
        "step": step,
        "reason": proposal.reason,
        "evidence": list(proposal.evidence),
        "next": None if proposal.next is None else list(proposal.next),
        "soft_changes": [
            {"task": change.task, "add": list(change.add),
             "remove": list(change.remove)}
            for change in proposal.soft_changes
        ],
    }


def apply_replan(plan: Plan, proposal: ReplanProposal, *,
                 step: int, gate: ReplanGate,
                 evidence_ok: EvidenceCheck = default_evidence_ok,
                 store: PlanStore | None = None) -> Plan:
    """Apply a model proposal only after all scheduler checks pass."""
    if not proposal.actor.strip():
        raise ReplanRejected("proposal 缺 actor")
    if not proposal.reason.strip():
        raise ReplanRejected("proposal 缺 reason")
    gate.check(step, proposal.evidence)
    validate_plan(plan)

    updated = _with_soft_changes(plan, proposal.soft_changes)
    new_next = plan.next if proposal.next is None else tuple(proposal.next)
    updated = replace(updated, next=new_next)
    validate_dag(updated)

    task_map = {task.id: task for task in updated.tasks}
    for task_id in new_next:
        task = task_map.get(task_id)
        if task is None:
            raise ReplanRejected(f"next 指向不存在任务 {task_id}")
        if task.status != "pending":
            raise ReplanRejected(
                f"next 任务 {task_id} 不是 pending（{task.status}）")
        missing = [dep for dep in task.hard_deps
                   if not evidence_ok(task_map[dep])]
        if missing:
            raise ReplanRejected(
                f"next 任务 {task_id} 前驱未满足：{missing}")
    if updated == plan:
        raise ReplanRejected("proposal 没有实际变化")
    if store is not None:
        updated = store.save(
            updated, actor=proposal.actor, note=proposal.reason)
        store.append_event(
            "replan.applied", actor=proposal.actor,
            data=_proposal_data(proposal, step),
        )
    gate.record(step, proposal.evidence)
    return updated
