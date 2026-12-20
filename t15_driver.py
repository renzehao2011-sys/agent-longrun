"""T15 driver first slice: initial planning -> plan.md -> step execution.

This is intentionally small and injectable: planning uses the real
questioner/clarify callbacks, execution uses an injected executor, and the
driver handles plan persistence, evidence-based task completion, step gates,
and the rolling window projection. The driving model/subagent and milestone
review loop are added by later T15/T15-O4 wiring.
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass, replace
from typing import Any, Callable, Mapping, Sequence

from checkpoint_review import run_checkpoint_review
from dag_scheduler import readiness
from gate_adapter import GateManifest, LayerResult, run_layer
from plan_state import Plan, PlanStore, Task, project_window, validate_plan
from planning_loop import PlanDraft, PlanningResult, run_initial_planning


class DriverError(RuntimeError):
    """Driver state or handoff is invalid."""


@dataclass(frozen=True)
class PrepareOutcome:
    status: str
    plan: Plan | None = None
    planning: PlanningResult | None = None
    reason: str = ""


@dataclass(frozen=True)
class StepRequest:
    root: pathlib.Path
    plan: Plan
    task: Task
    window: Mapping[str, Any]


@dataclass(frozen=True)
class StepOutcome:
    ok: bool
    evidence: tuple[str, ...] = ()
    changed_paths: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class StepRecord:
    status: str
    plan: Plan
    task_id: str = ""
    gate: LayerResult | None = None
    review: Mapping[str, Any] | None = None
    reason: str = ""


@dataclass(frozen=True)
class RunResult:
    status: str
    plan: Plan
    steps: tuple[StepRecord, ...] = ()


class T15Driver:
    def __init__(
        self,
        root: str | pathlib.Path,
        store: PlanStore,
        manifest: GateManifest,
        executor: Callable[[StepRequest], StepOutcome],
        reviewer: Callable[..., Mapping[str, Any]] | None = None,
    ) -> None:
        self.root = pathlib.Path(root)
        self.store = store
        self.manifest = manifest
        self.executor = executor
        self.reviewer = reviewer

    def prepare(
        self,
        task: str,
        *,
        questioner: Callable[..., Sequence[Mapping[str, Any]]],
        clarifier: Callable[..., Any],
        planner: Callable[..., PlanDraft],
        confirm: Callable[[PlanDraft], bool],
        conn: Any = None,
        answerer: Callable[[Any], str | None] | None = None,
        allow_assume: bool = False,
        max_questions: int | None = None,
        max_rounds: int = 3,
    ) -> PrepareOutcome:
        planning = run_initial_planning(
            task, self.root, conn,
            questioner=questioner, clarifier=clarifier,
            planner=planner, confirm=confirm, answerer=answerer,
            allow_assume=allow_assume, max_questions=max_questions,
            max_rounds=max_rounds,
        )
        if planning.status != "ready" or planning.plan is None:
            return PrepareOutcome(
                planning.status, None, planning, planning.reason)
        draft = planning.plan
        plan = self._plan_from_draft(draft)
        saved = self.store.save(
            plan, actor="planner",
            note=f"initial plan: {draft.framework or draft.plan[:160]}",
        )
        return PrepareOutcome("ready", saved, planning)

    @staticmethod
    def _plan_from_draft(draft: PlanDraft) -> Plan:
        if not draft.tasks:
            raise DriverError("initial PlanDraft 必须含 tasks")
        plan = validate_plan(Plan(
            plan_id=draft.plan_id,
            goal=draft.goal,
            done_when=tuple(draft.done_when),
            constraints=tuple(draft.constraints),
            budget=dict(draft.budget),
            big_step=draft.big_step,
            now=draft.now,
            next=tuple(draft.next),
            blocked=tuple(draft.blocked),
            parked=tuple(draft.parked),
            tasks=tuple(draft.tasks),
        ))
        if not plan.done_when:
            raise DriverError("initial PlanDraft 必须含 done_when")
        return plan

    @staticmethod
    def _task(plan: Plan, task_id: str) -> Task:
        for task in plan.tasks:
            if task.id == task_id:
                return task
        raise DriverError(f"task 不存在：{task_id}")

    def _current_task(self, plan: Plan) -> Task | None:
        if plan.now:
            task = self._task(plan, plan.now)
            if task.status != "done":
                return task
        ready = readiness(plan).ready
        return self._task(plan, ready[0]) if ready else None

    def _activate(self, plan: Plan, task: Task) -> Plan:
        tasks = tuple(
            replace(item, status="active")
            if item.id == task.id and item.status == "pending" else item
            for item in plan.tasks
        )
        return replace(plan, now=task.id, tasks=tasks)

    def run_step(self) -> StepRecord:
        if not self.store.exists():
            raise DriverError("没有 plan.md；先 prepare")
        plan = self.store.load()
        task = self._current_task(plan)
        if task is None:
            return StepRecord("idle", plan, reason="没有 ready/active 任务")
        active_plan = self._activate(plan, task)
        if active_plan != plan:
            plan = self.store.save(
                active_plan, actor="driver", note=f"start {task.id}")
        task = self._task(plan, task.id)
        request = StepRequest(
            root=self.root, plan=plan, task=task,
            window=project_window(plan),
        )
        outcome = self.executor(request)
        if not outcome.ok:
            return StepRecord(
                "failed", plan, task.id,
                reason=outcome.note or "executor failed",
            )
        if not outcome.evidence:
            return StepRecord(
                "failed", plan, task.id,
                reason="executor returned no evidence",
            )
        gate = run_layer(
            self.manifest, "step", self.root,
            changed_paths=outcome.changed_paths,
        )
        if not gate.passed:
            return StepRecord(
                "gate_failed", plan, task.id, gate=gate,
                reason="step gate failed",
            )
        review = None
        if self.reviewer is not None:
            review = run_checkpoint_review(
                self.manifest, self.root,
                node_id=task.id, node_kind="key_node",
                plan_revision=plan.revision,
                reviewer=self.reviewer, layer="milestone",
                trigger="marked_done",
            )
            if review.report.get("verdict") != "PROCEED":
                return StepRecord(
                    "review_blocked", plan, task.id, gate=gate,
                    review=review.report,
                    reason=f"review verdict: {review.report.get('verdict')}",
                )
        tasks = tuple(
            replace(item, status="done",
                    evidence=(*item.evidence, *outcome.evidence))
            if item.id == task.id else item
            for item in plan.tasks
        )
        updated = replace(plan, tasks=tasks)
        ready = readiness(updated).ready
        updated = replace(updated, now=ready[0] if ready else "")
        saved = self.store.save(
            updated, actor="driver",
            note=outcome.note or f"completed {task.id}",
        )
        return StepRecord(
            "ok", saved, task.id, gate=gate,
            review=review.report if review is not None else None,
            reason=outcome.note,
        )

    def run(self, *, max_steps: int = 1) -> RunResult:
        if max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        records: list[StepRecord] = []
        for _ in range(max_steps):
            record = self.run_step()
            records.append(record)
            if record.status != "ok":
                break
        plan = self.store.load()
        if all(task.status == "done" for task in plan.tasks):
            status = "completed"
        elif records and records[-1].status != "ok":
            status = records[-1].status
        else:
            status = "running"
        return RunResult(status, plan, tuple(records))
