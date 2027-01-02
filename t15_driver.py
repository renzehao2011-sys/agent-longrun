"""T15 driver first slice: initial planning -> plan.md -> step execution.

This is intentionally small and injectable: planning uses the real
questioner/clarify callbacks, execution uses an injected executor, and the
driver handles plan persistence, evidence-based task completion, step gates,
and the rolling window projection. The driving model/subagent and milestone
review loop are added by later T15/T15-O4 wiring.
"""
from __future__ import annotations

import pathlib
import time
import json
import base64
import hashlib
import re
import shlex
import copy
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Mapping, Sequence

from ask_queue import (
    append_assumed_decisions,
    mark_human_resolution,
    mark_resolution,
)
from ambiguity import (
    StructuredGap,
    prepare_reason_type,
    replan_reason_type,
    run_reason_type,
    step_reason_type,
)
from checkpoint_review import (
    ReviewTriggerInput,
    review_triggers,
    run_checkpoint_review,
)
from cost_ledger import CostContext, CostLedger
from dag_scheduler import readiness, validate_dag
from decision_gate import (
    DecisionQueue,
    DecisionRecord,
    compute_basis_status,
    decision_content_key,
)
from decision_rework import apply_decision_rework, apply_requirement_rework
from decision_store import DecisionStore
from gate_adapter import GateManifest, LayerResult, run_layer
from goal_drift import (
    DriftPolicy,
    GoalDriftMonitor,
    LEVEL_HUMAN,
    LEVEL_REVISE,
    LEVEL_WARN,
)
from hitl import OperationRequest
from irreversible import is_irreversible_decision
from operation_log import OperationLog
from plan_state import Plan, PlanStore, Task, project_window, validate_plan
from planning_loop import PlanDraft, PlanningResult, run_initial_planning
from review_queue import HumanReviewItem, ReviewQueue
from run_receipt import write_receipt
from runtime_log import RuntimeLog, artifact_delta, gate_payload
from workflow import context_policy as t7_context_policy
from workflow import requirements as t9_requirements
from workflow import store as t9_store


class DriverError(RuntimeError):
    """Driver state or handoff is invalid."""


@dataclass(frozen=True)
class PrepareOutcome:
    status: str
    plan: Plan | None = None
    planning: PlanningResult | None = None
    reason: str = ""
    reason_type: str = ""

    def __post_init__(self) -> None:
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type",
                prepare_reason_type(self.status))


@dataclass(frozen=True)
class StepRequest:
    root: pathlib.Path
    plan: Plan
    task: Task
    window: Mapping[str, Any]
    source_task: str = ""
    requirements: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    retention_signals: Any = None


@dataclass(frozen=True)
class StepOutcome:
    ok: bool
    evidence: tuple[str, ...] = ()
    changed_paths: tuple[str, ...] = ()
    decisions: tuple[DecisionRecord, ...] = ()
    tokens_used: int = 0
    turn_tokens: tuple[int, ...] = ()
    calls: int = 0
    turn_kinds: tuple[str, ...] = ()
    aborted: str = ""
    pre_images: tuple[tuple[str, bytes | None], ...] = ()
    post_images: tuple[tuple[str, bytes | None], ...] = ()
    note: str = ""


@dataclass(frozen=True)
class StepRecord:
    status: str
    plan: Plan
    task_id: str = ""
    gate: LayerResult | None = None
    review: Mapping[str, Any] | None = None
    decisions: Mapping[str, str] | None = None
    reason: str = ""
    reason_type: str = ""
    gap_details: tuple[StructuredGap, ...] = ()

    def __post_init__(self) -> None:
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type", step_reason_type(self.status))


@dataclass(frozen=True)
class RunResult:
    status: str
    plan: Plan
    steps: tuple[StepRecord, ...] = ()
    reason: str = ""
    reason_type: str = ""
    gap_details: tuple[StructuredGap, ...] = ()

    def __post_init__(self) -> None:
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type", run_reason_type(self.status))


@dataclass(frozen=True)
class ShortPlanRequest:
    root: pathlib.Path
    plan: Plan
    window: Mapping[str, Any]
    reason: str
    requirements_text: str = ""


@dataclass(frozen=True)
class ShortPlan:
    """New tasks for the next big step; empty tasks means the goal is done."""

    tasks: tuple[Task, ...] = ()
    big_step: str = ""
    now: str = ""
    next: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    parked: tuple[str, ...] = ()
    gaps: tuple[str, ...] = ()
    key_node_id: str = ""
    decisions: tuple[DecisionRecord, ...] = ()
    gap_details: tuple[StructuredGap, ...] = ()


@dataclass(frozen=True)
class ReplanOutcome:
    status: str
    plan: Plan
    gaps: tuple[str, ...] = ()
    reason: str = ""
    reason_type: str = ""
    gap_details: tuple[StructuredGap, ...] = ()

    def __post_init__(self) -> None:
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type", replan_reason_type(self.status))


@dataclass(frozen=True)
class ReplanReviewRequest:
    root: pathlib.Path
    plan: Plan
    reason: str
    window: Mapping[str, Any]
    big_step: str
    tasks: tuple[Task, ...]
    key_node_id: str = ""
    new_task_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class RollbackOutcome:
    tasks: tuple[str, ...] = ()
    restored: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()


def review_evidence_paths(root: pathlib.Path, task: Task,
                          changed_paths: Sequence[str] = ()) -> tuple[str, ...]:
    """Files named by verify/done_when that the reviewer may read as evidence."""
    text = " ".join((task.verify, task.done_when, task.title))
    found: list[str] = []
    base = root.resolve()
    for item in re.findall(r"[\w./-]+\.py", text):
        if item in changed_paths or item in found:
            continue
        try:
            path = (root / item).resolve()
            path.relative_to(base)
        except (OSError, ValueError):
            continue
        if path.is_file():
            found.append(item)
    return tuple(found)


class T15Driver:
    REVIEW_PENDING = "review.pending.json"
    SOURCE_HISTORY = "source.history"
    def __init__(
        self,
        root: str | pathlib.Path,
        store: PlanStore,
        manifest: GateManifest,
        executor: Callable[[StepRequest], StepOutcome],
        reviewer: Callable[..., Mapping[str, Any]] | None = None,
        short_planner: Callable[[ShortPlanRequest], ShortPlan] | None = None,
        decision_queue: DecisionQueue | None = None,
        decision_batch_size: int = 3,
        decision_reviewer: Callable[..., Mapping[str, str]] | None = None,
        decision_step_limit: int | None = None,
        decision_artifact_limit: int | None = None,
        operation_log: OperationLog | None = None,
        decision_store: DecisionStore | None = None,
        headless: bool = False,
        review_mode: str = "auto",
        cost_ledger: CostLedger | None = None,
        cost_context: CostContext | None = None,
        cost_warn_ratio: float = 0.8,
        drift_monitor: GoalDriftMonitor | None = None,
        drift_policy: DriftPolicy | None = None,
        hitl_shadow: Any | None = None,
        full_auto: Any | None = None,
        runtime_log: Any | None = None,
        replan_reviewer: Callable[[ReplanReviewRequest], Any] | None = None,
        max_replans: int | None = None,
        max_replan_streak: int | None = None,
    ) -> None:
        if review_mode not in ("auto", "every_step", "milestone",
                               "key_node"):
            raise ValueError(
                "review_mode must be auto/every_step/milestone/key_node")
        if not 0 < cost_warn_ratio <= 1:
            raise ValueError("cost_warn_ratio must be in (0, 1]")
        if decision_batch_size < 1:
            raise ValueError("decision_batch_size must be >= 1")
        if max_replans is not None and max_replans < 1:
            raise ValueError("max_replans must be >= 1")
        if max_replan_streak is not None and max_replan_streak < 1:
            raise ValueError("max_replan_streak must be >= 1")
        self.root = pathlib.Path(root)
        self.store = store
        self.manifest = manifest
        self.executor = executor
        self.reviewer = reviewer
        self.review_mode = review_mode
        self.cost_ledger = cost_ledger
        self.cost_context = cost_context
        self.cost_warn_ratio = cost_warn_ratio
        self.hitl_shadow = hitl_shadow
        self.full_auto = full_auto
        self.runtime_log = (
            runtime_log if runtime_log is not None
            else RuntimeLog(
                self.root,
                run_id=getattr(cost_ledger, "run_id", None)
                if cost_ledger is not None else None,
            )
        )
        self.replan_reviewer = replan_reviewer
        self.max_replans = max_replans
        self.max_replan_streak = max_replan_streak
        self._replan_streak = self._load_replan_streak()
        self._budget_warned: set[tuple[int, str]] = set()
        self.short_planner = short_planner
        # T9 execution-phase clarification callbacks are populated by prepare()
        # and reused by run_step()/replan().
        self._questioner: Callable[..., Any] | None = None
        self._clarifier: Callable[..., Any] | None = None
        self._answerer: Callable[[Any], str | None] | None = None
        self._allow_assume = False
        self._max_questions: int | None = None
        self._conn: Any = None
        self._clarify_rounds = 2
        self.decision_queue = decision_queue or DecisionQueue(
            batch_size=decision_batch_size)
        self.decision_reviewer = decision_reviewer
        self.decision_step_limit = decision_step_limit
        self.decision_artifact_limit = decision_artifact_limit
        self.decision_steps = 0
        self.decision_artifacts: set[str] = set()
        self.progress_steps_base = 0
        self.progress_artifacts_base = 0
        self.decision_tokens = 0
        self.started_at = time.time()
        self.decision_store = decision_store or DecisionStore(self.root)
        self.headless = headless
        if decision_queue is None and self.decision_store.exists():
            state = self.decision_store.load()
            self.decision_queue = state.queue
            self.decision_steps = state.steps
            self.decision_artifacts = set(state.artifacts)
            self.progress_steps_base = state.progress_steps
            self.progress_artifacts_base = state.progress_artifacts
            self.decision_tokens = state.tokens
            self.started_at = state.started_at or time.time()
        self.operation_log = operation_log or OperationLog(self.root)
        self.review_queue = ReviewQueue(self.root)
        self.drift = drift_monitor or GoalDriftMonitor(
            self.root, store=self.store, policy=drift_policy)

    def _set_cost_context(self, phase: str, task_id: str = "",
                          plan_revision: int = 0) -> None:
        if self.cost_context is None:
            return
        self.cost_context.phase = phase
        self.cost_context.task_id = task_id
        self.cost_context.plan_revision = plan_revision

    def _runtime_event(self, kind: str, data: Mapping[str, Any], *,
                       round: int | None = None,
                       plan_revision: int | None = None,
                       task_id: str = "", source: str = "") -> None:
        log = self.runtime_log
        if log is None:
            return
        try:
            log.event(
                kind, data, round=round, plan_revision=plan_revision,
                task_id=task_id, source=source)
        except Exception as exc:  # noqa: BLE001 - logging is auxiliary
            log.error = f"{type(exc).__name__}: {exc}"

    def _persist_decisions(self) -> None:
        self.decision_store.save(
            self.decision_queue,
            steps=self.decision_steps,
            artifacts=tuple(sorted(self.decision_artifacts)),
            tokens=self.decision_tokens,
            started_at=self.started_at,
            progress_steps=self.progress_steps_base,
            progress_artifacts=self.progress_artifacts_base,
        )

    def _add_planner_decisions(self, decisions, *, source: str
                               ) -> tuple[str, ...]:
        existing = {
            record.id: record for record in self.decision_queue.records}
        added: list[str] = []
        skipped: list[str] = []
        conflicts: list[str] = []
        for decision in decisions or ():
            if decision.id in existing:
                if (decision_content_key(existing[decision.id])
                        == decision_content_key(decision)):
                    skipped.append(decision.id)
                elif decision.id not in conflicts:
                    conflicts.append(decision.id)
                continue
            self.decision_queue.add(decision)
            existing[decision.id] = decision
            added.append(decision.id)
        if added:
            self._persist_decisions()
            self.store.append_event(
                "decision.proposed", actor=source,
                data={"ids": added, "origin": source})
            self.operation_log.record(
                "decision.proposed",
                zh=f"规划器提出决策 {added}（来源 {source}）。",
                en=f"Planner proposed decisions {added} (origin {source}).",
            )
        if skipped:
            self.operation_log.record(
                "decision.duplicate_skipped",
                zh=f"规划器重复提出已有决策，已跳过：{skipped}。",
                en=f"Planner repeated existing decisions; skipped: {skipped}.",
            )
        if conflicts:
            self.store.append_event(
                "decision.proposed_conflict", actor=source,
                data={"ids": conflicts, "origin": source})
            self.operation_log.record(
                "decision.duplicate_conflict",
                zh=(
                    "规划器对已有决策 id 提出了不同内容，已拒绝覆盖："
                    f"{conflicts}。"),
                en=(
                    "Planner proposed different content for existing "
                    f"decision ids; kept originals: {conflicts}."),
            )
        return tuple(added)

    def _merge_outcome_decisions(self, decisions):
        existing = {
            record.id: record for record in self.decision_queue.records}
        seen: dict[str, DecisionRecord] = {}
        new: list[DecisionRecord] = []
        for decision in decisions or ():
            previous = existing.get(decision.id) or seen.get(decision.id)
            if previous is not None:
                if (decision_content_key(previous)
                        != decision_content_key(decision)):
                    return (), f"decision id conflict: {decision.id}"
                continue
            seen[decision.id] = decision
            new.append(decision)
        return tuple(new), ""

    def _observe_basis_ref(self, ref, plan: Plan) -> str:
        if not ref.checkable:
            return "unknown"
        if ref.kind == "decision":
            decision = next(
                (item for item in self.decision_queue.records
                 if item.id == ref.ref), None)
            if decision is None:
                return "unknown"
            if decision.status in ("overridden", "stale"):
                return "invalidated"
            if decision.status == "confirmed":
                return "intact"
            return "unknown"
        if ref.kind == "requirement":
            anchor = ref.ref.split("#", 1)[-1].strip()
            if not anchor:
                return "unknown"
            try:
                text = (self.root / "REQUIREMENTS.md").read_text(
                    encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                return "invalidated"
            section = t9_requirements.section(text, anchor)
            if section is None:
                return "invalidated"
            data = t9_requirements.fields(text, anchor) or {}
            if str(data.get("source", "")).strip().upper() == "STALE":
                return "invalidated"
            if not ref.snapshot.startswith("sha256:"):
                return "unknown"
            digest = hashlib.sha256(
                section.encode("utf-8")).hexdigest()
            return (
                "intact" if ref.snapshot == f"sha256:{digest}"
                else "invalidated")
        if ref.kind == "test":
            test_ref = ref.ref.strip()
            if test_ref.startswith("pytest "):
                test_ref = test_ref[len("pytest "):].strip()
            test_path = test_ref.split("::", 1)[0].strip()
            if not test_path:
                return "unknown"
            if not (self.root / test_path).is_file():
                return "invalidated"
            if ref.snapshot.startswith("sha256:"):
                try:
                    path = (self.root / test_path).resolve()
                    path.relative_to(self.root.resolve())
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                except (OSError, ValueError):
                    return "unknown"
                return (
                    "intact" if ref.snapshot == f"sha256:{digest}"
                    else "weakened")
            if ref.snapshot.lower() not in ("pass", "passed", "ok"):
                return "unknown"
            for task in reversed(getattr(plan, "tasks", ())):
                tests_evidence: list[str] = []
                verify_lines: list[str] = []
                result_evidence: dict[str, str] = {}
                for line in task.evidence:
                    text = str(line)
                    if text.startswith("tests:"):
                        tests_evidence.extend(
                            part.strip()
                            for part in re.split(
                                r"[,\s]+", text[len("tests:"):])
                            if part.strip())
                    if text.startswith("test-result:"):
                        rest = text[len("test-result:"):].strip()
                        parts = rest.split(None, 1)
                        if (len(parts) == 2
                                and parts[0] in ("PASS", "FAIL")):
                            for part in re.split(r"[,\s]+", parts[1]):
                                if part.strip():
                                    result_evidence[part.strip()] = parts[0]
                    if text.startswith("verify:"):
                        verify_lines.append(text)
                matched = (
                    test_path in tests_evidence
                    or test_path in result_evidence
                    or test_path in str(getattr(task, "verify", "")))
                if not matched:
                    continue
                if test_path in result_evidence:
                    return (
                        "intact" if result_evidence[test_path] == "PASS"
                        else "invalidated")
                if any(line.startswith("verify:PASS")
                       for line in verify_lines):
                    return "intact"
                if any(line.startswith("verify:FAIL")
                       for line in verify_lines):
                    return "invalidated"
                return "unknown"
            return "unknown"
        if ref.kind in ("code", "artifact"):
            if not ref.snapshot.startswith("sha256:"):
                return "unknown"
            rel = ref.ref.split("#", 1)[0]
            try:
                base = self.root.resolve()
                path = (self.root / rel).resolve()
                path.relative_to(base)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
            except (OSError, ValueError):
                return "unknown"
            return (
                "intact" if ref.snapshot == f"sha256:{digest}"
                else "weakened")
        return "unknown"

    def _basis_observations(self, plan: Plan) -> dict[str, str]:
        observations: dict[str, str] = {}
        for decision in self.decision_queue.records:
            for ref in decision.confidence_basis:
                observations.setdefault(
                    ref.ref, self._observe_basis_ref(ref, plan))
        return observations

    def refresh_decision_basis(self,
                               observations: Mapping[str, str] | None = None
                               ) -> tuple[tuple[str, str], ...]:
        if observations is None:
            if not self.store.exists():
                return ()
            observations = self._basis_observations(self.store.load())
        changed: list[tuple[str, str]] = []
        for decision in self.decision_queue.records:
            status = compute_basis_status(
                decision.confidence_basis, dict(observations))
            if status != decision.basis_status:
                self.decision_queue.set_basis_status(decision.id, status)
                changed.append((decision.id, status))
        if changed:
            self._persist_decisions()
            self.store.append_event(
                "decision.basis_recomputed", actor="driver",
                data={"changed": [
                    {"decision_id": decision_id, "basis_status": status}
                    for decision_id, status in changed
                ]})
            self.operation_log.record(
                "decision.basis_recomputed",
                zh=f"决策依据状态重算：{dict(changed)}。",
                en=f"Recomputed decision basis status: {dict(changed)}.",
            )
        return tuple(changed)

    def _pending_review_path(self) -> pathlib.Path:
        return self.root / self.REVIEW_PENDING

    def _write_pending_review(self, plan: Plan, task: Task,
                              outcome: StepOutcome) -> None:
        decisions = []
        seen: set[str] = set()
        for decision in outcome.decisions:
            if decision.id in seen:
                continue
            seen.add(decision.id)
            decisions.append(decision)
        self._pending_review_path().write_text(json.dumps({
            "plan_revision": plan.revision,
            "task_id": task.id,
            "changed_paths": list(outcome.changed_paths),
            "evidence": list(outcome.evidence),
            "decisions": DecisionQueue(tuple(decisions)).to_dict(),
            "note": outcome.note,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _read_pending_review(self, plan: Plan):
        path = self._pending_review_path()
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        task_id = data.get("task_id")
        task = next((item for item in plan.tasks
                     if item.id == task_id), None)
        if (data.get("plan_revision") != plan.revision
                or task is None or task.status == "done"):
            return None
        decisions = tuple(
            DecisionQueue.from_dict(data.get("decisions") or []).records)
        outcome = StepOutcome(
            ok=True,
            evidence=tuple(data.get("evidence") or ()),
            changed_paths=tuple(data.get("changed_paths") or ()),
            decisions=decisions,
            note=str(data.get("note", "")),
            tokens_used=0,
        )
        return task, outcome

    def _resume_pending_review(self, task: Task, outcome: StepOutcome):
        self._pending_review_path().unlink(missing_ok=True)
        original = self.executor
        self.executor = lambda request: outcome
        try:
            return self.run_step()
        finally:
            self.executor = original

    @staticmethod
    def _human_override_reviewer(item: HumanReviewItem, reason: str):
        base = copy.deepcopy(dict(item.report or {}))

        def reviewer(request):
            report = copy.deepcopy(base)
            report["review_id"] = request.review_id
            report["reviewer"] = {
                "model": "human", "session": f"human:{item.id}",
                "readonly": True,
            }
            report["verdict"] = "PROCEED"
            report["human_required"] = False
            report["summary"] = (
                f"HUMAN ACCEPT ({item.id}): {reason or 'no reason recorded'} | "
                + str(base.get("summary", ""))
            )
            return report

        return reviewer

    def accept_review(self, item_id: str, reason: str = ""):
        """Human accepts an open review block; rerun only the review stage."""
        item = self.review_queue.get(item_id)
        if item.status != "open":
            raise DriverError(f"review item is not open: {item_id}")
        report = item.report or {}
        if not report:
            raise DriverError("review item has no report; retry review instead")
        blockers = [
            finding for finding in (report.get("findings") or ())
            if finding.get("severity") == "blocker"
        ]
        if blockers:
            raise DriverError("human accept cannot override blocker findings")
        plan = self.store.load()
        pending = self._read_pending_review(plan)
        if pending is None or pending[0].id != item.task_id \
                or plan.revision != item.plan_revision:
            raise DriverError("no matching pending review for this item")
        self.review_queue.resolve(item_id, "accepted", reason)
        original = self.reviewer
        self.reviewer = self._human_override_reviewer(item, reason)
        try:
            result = self.run_step()
        except Exception:
            self.review_queue.reopen(item_id)
            raise
        finally:
            self.reviewer = original
        if result.status != "ok":
            self.review_queue.reopen(item_id)
        return result

    def reject_review(self, item_id: str, reason: str = ""):
        """Human requests changes: resolve the item, roll source back, clear review."""
        item = self.review_queue.get(item_id)
        if item.status != "open":
            raise DriverError(f"review item is not open: {item_id}")
        plan = self.store.load()
        pending = self._read_pending_review(plan)
        if pending is None or pending[0].id != item.task_id:
            raise DriverError("no matching pending review for this item")
        self.review_queue.resolve(item_id, "changes_requested", reason)
        rolled = self.rollback_tasks((item.task_id,))
        self._pending_review_path().unlink(missing_ok=True)
        self.operation_log.record(
            "human.review_rejected",
            zh=f"人工要求修改 {item.task_id}（{item_id}）：{reason}；源码回滚 restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
            en=f"Human requested changes for {item.task_id} ({item_id}): {reason}; source rollback restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return rolled

    def resolve_decision(self, decision_id: str, choice: str,
                         reason: str = "", *, actor: str = "human",
                         source: str | None = None,
                         approval: str | None = None):
        """Resolve an open DecisionRecord after human or auto review.

        Choosing a non-recommended option applies plan rework and source
        rollback for affected/downstream tasks; choosing the recommendation
        only closes the decision.  ``actor``/``source`` keep automatic
        resolutions distinguishable from human ones.
        """
        record = next((item for item in self.decision_queue.records
                       if item.id == decision_id), None)
        if record is None:
            raise KeyError(decision_id)
        if (record.status == "confirmed"
                and record.resolution_source == "assume"):
            record = self.decision_queue.reopen_assumed(decision_id)
        source_value = source or (
            "user" if actor == "human" else "t22_fullauto")
        resolved = self.decision_queue.resolve(
            decision_id, choice, source=source_value)
        plan = self.store.load()
        outcome = None
        rolled = RollbackOutcome()
        if choice != record.recommendation:
            outcome = apply_decision_rework(plan, record, choice)
            if outcome.affected_tasks:
                plan = self.store.save(
                    outcome.plan, actor=actor,
                    note=f"{actor} decision {decision_id} -> {choice}",
                )
                rolled = self.rollback_tasks(outcome.affected_tasks)
        self._persist_decisions()
        if actor == "human":
            mark_human_resolution(
                self.root / "ASK_QUEUE.md", decision_id, choice, reason)
        else:
            mark_resolution(
                self.root / "ASK_QUEUE.md", decision_id, choice, reason,
                label="自动审查", source=approval or actor)
        self.store.append_event("decision.resolved", actor=actor, data={
            "decision_id": decision_id,
            "choice": choice,
            "reason": reason,
            "affected_tasks": list(outcome.affected_tasks) if outcome else [],
            "rollback_restored": list(rolled.restored),
            "rollback_conflicts": list(rolled.conflicts),
            "source": source_value,
            "approval": approval,
        })
        if actor == "human":
            log_kind = "decision.resolved"
            zh_prefix = "人工选择决策"
            en_prefix = "Human resolved decision"
        else:
            log_kind = "decision.auto_resolved"
            zh_prefix = f"自动决策（{actor}）"
            en_prefix = f"Auto resolved decision ({actor})"
        affected_text = list(outcome.affected_tasks) if outcome else []
        self.operation_log.record(
            log_kind,
            zh=f"{zh_prefix} {decision_id} = {choice}：{reason}；返工任务 {affected_text}，源码回滚 restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
            en=f"{en_prefix} {decision_id} = {choice}: {reason}; rework tasks {affected_text}, source rollback restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return resolved

    def accept_progress(self, reason: str, *, actor: str = "human",
                        approval: str | None = None) -> Plan:
        """Accept the current progress checkpoint and reset its bases."""
        if not self.store.exists():
            raise DriverError("没有 plan.md")
        plan = self.store.load()
        self._reset_progress_bases()
        self._persist_decisions()
        self.store.append_event(
            "decision.progress_accepted", actor=actor,
            data={"reason": reason, "plan_revision": plan.revision,
                  "approval": approval},
        )
        if actor == "human":
            zh = f"人工接受进度检查点：{reason}（plan revision {plan.revision}）。"
            en = f"Human accepted progress checkpoint: {reason} (plan revision {plan.revision})."
        else:
            zh = f"自动接受进度检查点（{actor}）：{reason}（plan revision {plan.revision}）。"
            en = f"Auto accepted progress checkpoint ({actor}): {reason} (plan revision {plan.revision})."
        self.operation_log.record(
            "decision.progress_accepted",
            zh=zh, en=en,
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return plan

    def invalidate_requirement(self, requirement_id: str):
        """Reopen plan tasks that cite a newly human-answered requirement."""
        if not self.store.exists():
            return RollbackOutcome()
        plan = self.store.load()
        outcome = apply_requirement_rework(plan, requirement_id)
        if not outcome.affected_tasks:
            return RollbackOutcome()
        saved = self.store.save(
            outcome.plan, actor="user",
            note=f"requirement changed: {requirement_id}",
        )
        rolled = self.rollback_tasks(outcome.affected_tasks)
        self.store.append_event("requirement.rework", actor="user", data={
            "requirement_id": requirement_id,
            "affected_tasks": list(outcome.affected_tasks),
            "rollback_restored": list(rolled.restored),
            "rollback_conflicts": list(rolled.conflicts),
        })
        self.operation_log.record(
            "requirement.rework",
            zh=f"人工回填需求 {requirement_id}，返工任务 {list(outcome.affected_tasks)}；plan revision {saved.revision}，源码回滚 restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
            en=f"Human requirement {requirement_id} changed; rework tasks {list(outcome.affected_tasks)}; plan revision {saved.revision}, source rollback restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return rolled

    def _source_history_path(self, task_id: str) -> pathlib.Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", task_id)
        return self.root / self.SOURCE_HISTORY / f"{safe}.json"

    @staticmethod
    def _safe_source_rel(rel: str) -> str:
        pure = pathlib.PurePosixPath(rel)
        if pure.is_absolute() or ".." in pure.parts:
            raise DriverError(f"source snapshot path unsafe: {rel}")
        return rel

    def _save_source_history(self, task: Task, outcome: StepOutcome) -> None:
        if not outcome.pre_images and not outcome.post_images:
            return
        changed = set(outcome.changed_paths)

        def encoded(items):
            return {
                self._safe_source_rel(rel):
                    None if value is None else base64.b64encode(value).decode("ascii")
                for rel, value in items if rel in changed
            }
        path = self._source_history_path(task.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "task_id": task.id,
            "pre": encoded(outcome.pre_images),
            "post": encoded(outcome.post_images),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _record_hitl_shadow(self, task: Task, outcome: StepOutcome) -> None:
        """Record operation-level risk in shadow mode; never block execution."""
        gate = self.hitl_shadow
        if gate is None:
            return
        try:
            post = dict(outcome.post_images)
            for rel in outcome.changed_paths:
                value = post.get(rel)
                digest = (
                    hashlib.sha256(value).hexdigest()[:16]
                    if isinstance(value, (bytes, bytearray)) else "")
                gate.observe(OperationRequest(
                    "file.write",
                    {"path": rel, "content_hash": digest,
                     "task_id": task.id},
                    scope={"task_id": task.id},
                    actor="executor", reason=outcome.note or "",
                    evidence_refs=(f"task:{task.id}",),
                    side_effect="local", reversible=True,
                ))
            if outcome.ok and task.verify:
                try:
                    command = shlex.split(task.verify)
                except ValueError:
                    command = task.verify.split()
                if command:
                    gate.observe(OperationRequest(
                        "command.verify",
                        {"command": command, "task_id": task.id},
                        scope={"task_id": task.id},
                        actor="executor", reason=outcome.note or "",
                        evidence_refs=(f"task:{task.id}",),
                        side_effect="local", reversible=True,
                    ))
        except Exception as exc:  # shadow must not change the run result
            self.operation_log.record(
                "hitl.shadow_failed",
                zh=f"任务 {task.id} 的 HITL 影子记录失败：{type(exc).__name__}: {exc}。",
                en=f"HITL shadow recording failed for task {task.id}: {type(exc).__name__}: {exc}.",
            )

    def _load_source_history(self, task_id: str) -> dict | None:
        path = self._source_history_path(task_id)
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    @staticmethod
    def _decode_source(value: str | None) -> bytes | None:
        if value is None:
            return None
        return base64.b64decode(value.encode("ascii"))

    def rollback_tasks(self, task_ids: Sequence[str]) -> RollbackOutcome:
        """Restore source files changed by done tasks, safely.

        A file is rolled back only when its current bytes equal the post-image
        of the latest affected task. This avoids clobbering a later, unaffected
        task's changes. Earliest affected pre-image wins for shared files.
        """
        plan = self.store.load()
        order = {task.id: index for index, task in enumerate(plan.tasks)}
        snapshots = []
        for task_id in dict.fromkeys(task_ids):
            if task_id not in order:
                continue
            history = self._load_source_history(task_id)
            if history is None:
                continue
            pre = {rel: self._decode_source(value)
                   for rel, value in (history.get("pre") or {}).items()}
            post = {rel: self._decode_source(value)
                    for rel, value in (history.get("post") or {}).items()}
            snapshots.append((order[task_id], task_id, pre, post))
        if not snapshots:
            return RollbackOutcome(tasks=tuple(task_ids))
        files = sorted({
            rel for _, _, pre, post in snapshots
            for rel in (*pre, *post)
        })
        candidates = {}
        conflicts = []
        for rel in files:
            entries = [
                (idx, task_id, pre.get(rel), post.get(rel))
                for idx, task_id, pre, post in snapshots
                if rel in pre or rel in post
            ]
            entries.sort()
            earliest = entries[0][2]
            latest_post = entries[-1][3]
            path = self.root / rel
            current = path.read_bytes() if path.is_file() else None
            if current != latest_post:
                conflicts.append(rel)
                continue
            candidates[rel] = earliest
        if conflicts:
            return RollbackOutcome(
                tasks=tuple(task for _, task, _, _ in sorted(snapshots)),
                conflicts=tuple(conflicts),
            )
        restored = []
        for rel, content in candidates.items():
            path = self.root / rel
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            restored.append(rel)
        return RollbackOutcome(
            tasks=tuple(task for _, task, _, _ in sorted(snapshots)),
            restored=tuple(restored),
        )

    def _budget_reason(self, plan: Plan) -> str:
        budget = plan.budget or {}
        rounds = budget.get("rounds")
        if rounds is not None and self.decision_steps >= int(rounds):
            return f"rounds {self.decision_steps} >= {rounds}"
        tokens = budget.get("tokens")
        spent = (self.cost_ledger.total_tokens_out()
                 if self.cost_ledger is not None else self.decision_tokens)
        if tokens is not None and spent >= int(tokens):
            return f"tokens {spent} >= {tokens}"
        wall = budget.get("wall", budget.get("wall_sec"))
        if wall is not None and time.time() - self.started_at >= float(wall):
            return f"wall {time.time() - self.started_at:.0f}s >= {wall}s"
        return ""

    def _maybe_warn_budget(self, plan: Plan) -> None:
        if self.cost_ledger is None:
            return
        tokens = (plan.budget or {}).get("tokens")
        if tokens is None or int(tokens) <= 0:
            return
        spent = self.cost_ledger.total_tokens_out()
        if spent < int(tokens) * self.cost_warn_ratio:
            return
        key = (int(tokens), round(float(self.cost_warn_ratio), 6))
        if key in self._budget_warned:
            return
        self._budget_warned.add(key)
        self.operation_log.record(
            "budget.warning",
            zh=f"成本预警：本 run 已用 {spent} / {tokens} tokens（比例阈值 {self.cost_warn_ratio:.0%}）。",
            en=f"Cost warning: this run used {spent} / {tokens} tokens (ratio threshold {self.cost_warn_ratio:.0%}).",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )

    def _progress_acceptance_configured(self) -> bool:
        """Whether O6 progress acceptance is enabled for this driver.

        Default runs configure none of these and keep the old behavior: the
        milestone/budget events do not interrupt execution on their own.
        """
        return (
            self.decision_reviewer is not None
            or self.decision_step_limit is not None
            or self.decision_artifact_limit is not None
        )

    def _rollback_hint(self, revision: int,
                       changed_paths: Sequence[str] = ()) -> tuple[str, str]:
        if revision > 0 and self.store.snapshot_path(revision).exists():
            rel = f"plan.history/plan-r{revision:04d}.md"
            zh = f"恢复计划：把 {rel} 复制为 plan.md。"
            en = f"To restore the plan, copy {rel} to plan.md."
        else:
            zh = "没有更早的 plan 快照可恢复。"
            en = "No earlier plan snapshot is available."
        if changed_paths:
            paths = ", ".join(changed_paths)
            zh += f" 代码变更文件：{paths}；代码回滚请用目标仓库的版本控制/审查归档。"
            en += f" Changed files: {paths}; use target-repo VCS/review archive for code rollback."
        return zh, en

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
        max_total_questions: int | None = None,
        max_rounds: int = 3,
    ) -> PrepareOutcome:
        self._set_cost_context("planning", "", 0)
        planning = run_initial_planning(
            task, self.root, conn,
            questioner=questioner, clarifier=clarifier,
            planner=planner, confirm=confirm, answerer=answerer,
            allow_assume=allow_assume, max_questions=max_questions,
            max_total_questions=max_total_questions,
            max_rounds=max_rounds,
        )
        if planning.status != "ready" or planning.plan is None:
            return PrepareOutcome(
                planning.status, None, planning, planning.reason)
        draft = planning.plan
        self._questioner = questioner
        self._clarifier = clarifier
        self._answerer = answerer
        self._allow_assume = allow_assume
        self._max_questions = max_questions
        self._conn = conn
        plan = self._plan_from_draft(draft)
        saved = self.store.save(
            plan, actor="planner",
            note=f"initial plan: {draft.framework or draft.plan[:160]}",
        )
        self.store.append_event(
            "plan.source_task", actor="planner",
            data={"task": task})
        self.drift.initialize(saved, overwrite=True)
        self.operation_log.record(
            "plan.prepare",
            zh=f"用户确认了初始规划，已保存 plan.md（revision {saved.revision}）。",
            en=f"User confirmed the initial plan and saved plan.md (revision {saved.revision}).",
            rollback_zh="初始计划，无需回滚；若要重做，删除 plan.md 后重新 prepare。",
            rollback_en="Initial plan; no rollback needed. To redo, delete plan.md and prepare again.",
        )
        self._add_planner_decisions(
            getattr(draft, "decisions", ()), source="initial_planner")
        self.refresh_decision_basis(self._basis_observations(saved))
        return PrepareOutcome("ready", saved, planning)

    @staticmethod
    def _plan_from_draft(draft: PlanDraft) -> Plan:
        if not draft.tasks:
            raise DriverError("initial PlanDraft 必须含 tasks")
        task_ids = {task.id for task in draft.tasks}
        normalized_tasks = []
        for task in draft.tasks:
            parent = task.parent
            if parent and parent == draft.plan_id:
                parent = ""
            if parent and parent not in task_ids:
                raise DriverError(
                    f"planner 输出非法 parent：{task.id} -> {parent}")
            normalized_tasks.append(replace(task, parent=parent))
        key_nodes = tuple(getattr(draft, "key_node_specs", ()) or ())
        current_key_node = getattr(draft, "current_key_node", "") if key_nodes else ""
        node_map: dict[str, Any] = {}
        big_step = draft.big_step
        if key_nodes:
            node_map = {node.id: node for node in key_nodes}
            bound = []
            for task in normalized_tasks:
                task = T15Driver._bind_key_node(task, key_nodes, node_map,
                                                current_key_node)
                bound.append(task)
            normalized_tasks = bound
            if not current_key_node or current_key_node not in node_map:
                raise DriverError(
                    "含 key_nodes 的 PlannerDraft 必须指定合法 current_key_node")
            big_step = T15Driver._key_node_label(
                node_map[current_key_node])
        elif current_key_node:
            raise DriverError("没有 key_nodes 时不能指定 current_key_node")
        done_when = tuple(dict.fromkeys((
            *draft.done_when,
            *(task.done_when for task in draft.tasks if task.done_when),
        )))
        if not done_when:
            raise DriverError("initial PlanDraft 必须含 done_when")
        plan = validate_plan(Plan(
            plan_id=draft.plan_id,
            goal=draft.goal,
            done_when=done_when,
            constraints=tuple(draft.constraints),
            budget=dict(draft.budget),
            big_step=big_step,
            now=draft.now,
            next=tuple(draft.next),
            blocked=tuple(draft.blocked),
            parked=tuple(draft.parked),
            tasks=tuple(normalized_tasks),
            key_nodes=key_nodes,
            current_key_node=current_key_node,
        ))
        return plan

    @staticmethod
    def _bind_key_node(task: Task, key_nodes, node_map,
                       current_key_node: str) -> Task:
        """Bind a task to a key node and verify its criterion belongs there."""
        if task.key_node_id:
            node = node_map.get(task.key_node_id)
            if node is None:
                raise DriverError(
                    f"任务 {task.id} 的 key_node_id 不存在：{task.key_node_id}")
        else:
            candidates = [
                node.id for node in key_nodes
                if task.done_when and task.done_when in node.done_when
            ]
            if current_key_node in candidates:
                node = node_map[current_key_node]
            elif len(candidates) == 1:
                node = node_map[candidates[0]]
            else:
                raise DriverError(
                    f"任务 {task.id} 无法绑定关键节点（候选 {candidates}）")
            task = replace(task, key_node_id=node.id)
        if not task.done_when or task.done_when not in node.done_when:
            raise DriverError(
                f"任务 {task.id} 的 done_when 不属于关键节点 {node.id}")
        return task

    @staticmethod
    def _task(plan: Plan, task_id: str) -> Task:
        for task in plan.tasks:
            if task.id == task_id:
                return task
        raise DriverError(f"task 不存在：{task_id}")

    def _current_task(self, plan: Plan) -> Task | None:
        if plan.key_nodes:
            node_id = plan.current_key_node
            if plan.now:
                task = self._task(plan, plan.now)
                if (task is not None and task.status != "done"
                        and task.key_node_id == node_id):
                    return task
            active = [task for task in plan.tasks
                      if task.status == "active"
                      and task.key_node_id == node_id]
            if len(active) == 1:
                return active[0]
            ready = readiness(plan).ready
            by_id = {task.id: task for task in plan.tasks}
            for task_id in ready:
                task = by_id.get(task_id)
                if task is not None and task.key_node_id == node_id:
                    return task
            return None
        if plan.now:
            task = self._task(plan, plan.now)
            if task is not None and task.status != "done":
                return task
        active = [task for task in plan.tasks if task.status == "active"]
        if len(active) == 1:
            return active[0]
        ready = readiness(plan).ready
        return self._task(plan, ready[0]) if ready else None

    def _effective_review_mode(self, plan: Plan) -> str:
        if self.review_mode == "auto":
            return "key_node" if plan.key_nodes else "every_step"
        if self.review_mode == "key_node" and not plan.key_nodes:
            return "milestone"
        return self.review_mode

    @staticmethod
    def is_plan_complete(plan: Plan) -> bool:
        if not all(task.status == "done" for task in plan.tasks):
            return False
        if not plan.key_nodes:
            return True
        return all(node.status == "done" for node in plan.key_nodes)

    @staticmethod
    def _current_key_node(plan: Plan):
        if not plan.key_nodes or not plan.current_key_node:
            return None
        return next((node for node in plan.key_nodes
                     if node.id == plan.current_key_node), None)

    @staticmethod
    def _key_node_label(node) -> str:
        return f"{node.id}: {node.title}"

    def _key_node_complete(self, plan: Plan,
                           node_id: str | None = None) -> bool:
        node = None
        if node_id:
            node = next((item for item in plan.key_nodes
                         if item.id == node_id), None)
        else:
            node = self._current_key_node(plan)
        if node is None:
            return False
        node_tasks = [task for task in plan.tasks
                      if task.key_node_id == node.id]
        if not node_tasks or any(
                task.status != "done" for task in node_tasks):
            return False
        covered = {task.done_when for task in node_tasks
                   if task.status == "done" and task.done_when}
        return set(node.done_when) <= covered

    def _key_node_changed_paths(self, plan: Plan, node,
                                fallback: Sequence[str] = ()) -> tuple[str, ...]:
        paths: list[str] = []
        for task in plan.tasks:
            if task.key_node_id != node.id:
                continue
            history = self._load_source_history(task.id)
            if isinstance(history, Mapping):
                for key in ("pre", "post"):
                    paths.extend((history.get(key) or {}).keys())
        if not paths:
            paths.extend(fallback)
        return tuple(dict.fromkeys(paths))

    def _key_node_evidence_paths(self, plan: Plan, node,
                                 changed_paths: Sequence[str] = ()) -> tuple[str, ...]:
        out: list[str] = []
        for task in plan.tasks:
            if task.key_node_id != node.id:
                continue
            out.extend(review_evidence_paths(
                self.root, task, changed_paths))
        return tuple(dict.fromkeys(out))

    def _refresh_now(self, plan: Plan) -> Plan:
        ready = readiness(plan).ready
        if plan.key_nodes:
            by_id = {task.id: task for task in plan.tasks}
            ready = [
                task_id for task_id in ready
                if by_id.get(task_id) is not None
                and by_id[task_id].key_node_id == plan.current_key_node
            ]
        return replace(plan, now=ready[0] if ready else "")

    def _advance_key_node(self, plan: Plan) -> tuple[Plan, str, str]:
        node = self._current_key_node(plan)
        if node is None:
            return plan, "", ""
        nodes = list(plan.key_nodes)
        index = next(i for i, item in enumerate(nodes) if item.id == node.id)
        nodes[index] = replace(node, status="done")
        next_node = next(
            (item for item in nodes[index + 1:] if item.status != "done"),
            None)
        if next_node is not None:
            next_index = next(
                i for i, item in enumerate(nodes) if item.id == next_node.id)
            nodes[next_index] = replace(next_node, status="active")
            next_id = next_node.id
        else:
            remaining = [item for item in nodes if item.status != "done"]
            if remaining:
                next_index = next(
                    i for i, item in enumerate(nodes)
                    if item.id == remaining[0].id)
                nodes[next_index] = replace(remaining[0], status="active")
                next_id = remaining[0].id
            else:
                next_id = ""
        updated = replace(
            plan, key_nodes=tuple(nodes), current_key_node=next_id,
            big_step=(
                self._key_node_label(next(
                    item for item in nodes if item.id == next_id))
                if next_id else ""),
        )
        return self._refresh_now(updated), node.id, next_id

    def _source_task(self) -> str:
        for event in reversed(self.store.events()):
            if event.kind == "plan.source_task":
                return str(event.data.get("task", "") or "")
        return ""

    # ── T9 execution-phase clarification / T7 retention ─────────

    def _clarify_conn(self):
        if self._conn is None:
            self._conn = t9_store.connect(self.root / "app.db")
        return self._conn

    def _requirements_text(self) -> str:
        path = self.root / "REQUIREMENTS.md"
        if not path.is_file():
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ""

    @staticmethod
    def _task_need_refs(task: Task) -> tuple[str, ...]:
        refs: list[str] = []
        for ref in task.requirement_refs:
            value = str(ref).strip().lstrip("#")
            # Planner models sometimes put prose/task numbers in
            # requirement_refs; only real A<n> anchors are requirement refs.
            if re.fullmatch(r"A\d+", value) and value not in refs:
                refs.append(value)
        for text in (task.title, task.done_when, task.verify):
            for ref in t9_requirements.need_refs(text):
                if ref not in refs:
                    refs.append(ref)
        return tuple(refs)

    def _missing_task_requirements(self, task: Task) -> tuple[str, ...]:
        refs = self._task_need_refs(task)
        if not refs:
            return ()
        text = self._requirements_text()
        missing: list[str] = []
        for ref in refs:
            data = t9_requirements.fields(text, ref) if text else None
            if data is None or not str(data.get("answer") or "").strip():
                missing.append(ref)
        return tuple(missing)

    def _answered_requirements(self, task: Task) -> dict[str, dict[str, Any]]:
        refs = self._task_need_refs(task)
        if not refs:
            return {}
        text = self._requirements_text()
        out: dict[str, dict[str, Any]] = {}
        for ref in refs:
            data = t9_requirements.fields(text, ref) if text else None
            if data is None:
                continue
            answer = str(data.get("answer") or "").strip()
            if not answer:
                continue
            out[ref] = {
                "field": data.get("field", ""),
                "question": data.get("question", ""),
                "answer": answer,
                "source": data.get("source", ""),
            }
        return out

    @staticmethod
    def _plan_summary(plan: Plan) -> str:
        tasks = "; ".join(
            f"{task.id}[{task.status}] {(task.title or '')[:80]}"
            for task in plan.tasks
        ) or "（无）"
        return (
            f"goal: {plan.goal}\n"
            f"big_step: {plan.big_step}\n"
            f"now: {plan.now}\n"
            f"done_when: {list(plan.done_when)}\n"
            f"tasks: {tasks}"
        )

    def _progress_text(self, plan: Plan) -> str:
        """Minimal PROGRESS-shaped text for T7 retention signals."""
        lines = ["# P: t15-driver", f"G: {plan.goal}", "DONE:"]
        for task in plan.tasks:
            if task.status == "done":
                lines.append(f"- {task.id} {(task.title or '')[:80]}")
        lines.append("NOW: " + (plan.now or ""))
        lines.append("NEXT:")
        lines.extend(f"- {item}" for item in plan.next)
        lines.append("BLOCK: 无")
        lines.append("DEBT: 无")
        lines.append("CUT:")
        return "\n".join(lines) + "\n"

    def _retention_signals(self, plan: Plan):
        if self._conn is None:
            return None
        return t7_context_policy.signals_from(
            self._conn, self._progress_text(plan), None,
        )

    def _requirement_ambiguity(
        self, missing_refs: Sequence[str],
    ) -> tuple[list[dict[str, Any]], tuple[str, ...]]:
        text = self._requirements_text()
        questions: list[dict[str, Any]] = []
        unresolved: list[str] = []
        for ref in missing_refs:
            data = t9_requirements.fields(text, ref) if text else None
            if data is None:
                unresolved.append(ref)
                continue
            question = str(data.get("question") or "").strip()
            options = [
                str(item).strip() for item in (data.get("options") or [])
                if str(item).strip()
            ]
            default = str(data.get("default") or "").strip()
            if not question or not options or not default:
                unresolved.append(ref)
                continue
            questions.append({
                "id": ref,
                "field": str(data.get("field") or ref),
                "question": question,
                "options": options,
                "default": default,
                "impact": str(data.get("impact") or ""),
            })
        return questions, tuple(unresolved)

    def _run_clarify(
        self,
        *,
        task_text: str,
        plan_text: str,
        gaps: Sequence[str],
        missing_refs: Sequence[str] = (),
    ) -> tuple[bool, str]:
        """Run one questioner/clarify round; fail-closed with a reason."""
        if self._clarifier is None:
            return False, "没有可用的 clarify 回调"
        questions: list[dict[str, Any]] = []
        if missing_refs:
            found, unresolved = self._requirement_ambiguity(missing_refs)
            if unresolved:
                return False, (
                    "缺需求锚点/定义：" + ", ".join(unresolved)
                )
            questions.extend(found)
        if gaps:
            if self._questioner is None:
                return False, "没有可用的 questioner 回调"
            try:
                raw = self._questioner(
                    task_text, self.root, plan=plan_text,
                    gaps=list(gaps),
                )
            except Exception as exc:  # noqa: BLE001 — fail closed
                return False, f"questioner 失败：{type(exc).__name__}: {exc}"
            generated = [
                dict(item) for item in (raw or ())
                if isinstance(item, Mapping)
            ]
            if not generated and not questions:
                return False, "questioner 没有为 gaps 提出新问题"
            questions.extend(generated)
        if not questions:
            return False, "没有可澄清的问题"
        ir = {
            "task": task_text,
            "ambiguity": questions,
            "need": list(missing_refs),
        }
        try:
            result = self._clarifier(
                ir, self.root, self._clarify_conn(),
                answerer=self._answerer,
                allow_assume=self._allow_assume,
                max_questions=self._max_questions,
            )
        except Exception as exc:  # noqa: BLE001 — fail closed
            return False, f"clarify 失败：{type(exc).__name__}: {exc}"
        if not getattr(result, "ok", False):
            return False, (
                getattr(result, "reason", "") or "clarification failed"
            )
        return True, ""

    def _clarify_task_requirements(self, task: Task) -> tuple[bool, str]:
        missing = self._missing_task_requirements(task)
        if not missing:
            return True, ""
        plan = self.store.load() if self.store.exists() else Plan(
            plan_id="", goal="", done_when=())
        ok, reason = self._run_clarify(
            task_text=(task.title + "\n" + task.done_when).strip(),
            plan_text=self._plan_summary(plan),
            gaps=(),
            missing_refs=missing,
        )
        if not ok:
            return False, reason
        still = self._missing_task_requirements(task)
        if still:
            return False, "澄清后仍缺需求回答：" + ", ".join(still)
        self.store.append_event(
            "requirements.clarified", actor="driver",
            data={"task_id": task.id, "refs": list(missing)},
        )
        self.operation_log.record(
            "requirements.clarified",
            zh=f"任务 {task.id} 的需求引用已澄清：{list(missing)}。",
            en=f"Requirement refs for task {task.id} clarified: {list(missing)}.",
            rollback_zh="需求回答已写入 REQUIREMENTS.md/claims；如需回滚请人工检查。",
            rollback_en="Requirement answers were written to REQUIREMENTS.md/claims; review before rollback.",
        )
        return True, ""

    def _clarify_short_plan_gaps(
        self, plan: Plan, gaps: Sequence[str], round_no: int,
    ) -> tuple[bool, str]:
        task_text = self._source_task() or plan.goal
        ok, reason = self._run_clarify(
            task_text=task_text,
            plan_text=self._plan_summary(plan),
            gaps=tuple(gaps),
        )
        if not ok:
            return False, reason
        self.store.append_event(
            "replan.clarified", actor="driver",
            data={"round": round_no, "gaps": list(gaps)},
        )
        self.operation_log.record(
            "replan.clarified",
            zh=f"短程规划缺口已澄清（第 {round_no} 轮）：{list(gaps)}。",
            en=f"Short planner gaps clarified (round {round_no}): {list(gaps)}.",
            rollback_zh="需求回答已写入 REQUIREMENTS.md/claims；如需回滚请人工检查。",
            rollback_en="Requirement answers were written to REQUIREMENTS.md/claims; review before rollback.",
        )
        return True, ""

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
        round_no = self.decision_steps + 1
        self._set_cost_context("step", "", plan.revision)
        self.refresh_decision_basis()
        pending = self._read_pending_review(plan)
        if pending is not None:
            self._set_cost_context("step", pending[0].id, plan.revision)
            blocked = self.review_queue.open_for(
                pending[0].id, plan.revision)
            if blocked is not None:
                return StepRecord(
                    "human_review_needed", plan, pending[0].id,
                    reason=blocked.id,
                )
            return self._resume_pending_review(*pending)
        revision_before_step = plan.revision
        drift = self.drift.observe(plan)
        if drift.level == LEVEL_WARN:
            self.store.append_event(
                "drift.warn", actor="driver",
                data={"reason": drift.reason, "mapped": list(drift.mapped),
                      "plan_revision": plan.revision})
            self.operation_log.record(
                "drift.warn",
                zh=f"目标偏离 WARN：{drift.reason}",
                en=f"Goal drift WARN: {drift.reason}",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
        elif drift.level in (LEVEL_REVISE, LEVEL_HUMAN):
            status = ("revise_required" if drift.level == LEVEL_REVISE
                      else "human_reproject_required")
            event_kind = ("drift.revise_required"
                          if drift.level == LEVEL_REVISE
                          else "drift.human_required")
            self.store.append_event(
                event_kind, actor="driver",
                data={"reason": drift.reason,
                      "unmapped_streak": drift.unmapped_streak,
                      "plan_revision": plan.revision})
            self.operation_log.record(
                event_kind,
                zh=f"目标偏离阻断（{status}）：{drift.reason}",
                en=f"Goal drift blocked ({status}): {drift.reason}",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return StepRecord(status, plan, reason=drift.reason)
        if all(task.status == "done" for task in plan.tasks):
            if not self.is_plan_complete(plan):
                return StepRecord(
                    "idle", plan,
                    reason="当前关键节点任务已完成，等待下一关键节点中规划")
            return StepRecord("idle", plan, reason="所有任务已完成")
        self._maybe_warn_budget(plan)
        budget_reason = self._budget_reason(plan)
        if budget_reason:
            self.operation_log.record(
                "budget.exhausted",
                zh=f"预算已耗尽（{budget_reason}），停止执行。",
                en=f"Budget exhausted ({budget_reason}); stopping execution.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            self._persist_decisions()
            return StepRecord("budget_exhausted", plan, reason=budget_reason)
        task = self._current_task(plan)
        if task is None:
            return StepRecord("idle", plan, reason="没有 ready/active 任务")
        self._set_cost_context("step", task.id, plan.revision)
        blocked = self.review_queue.open_for(task.id, plan.revision)
        if blocked is not None:
            return StepRecord(
                "human_review_needed", plan, task.id, reason=blocked.id,
            )
        missing = self._missing_task_requirements(task)
        if missing:
            self.operation_log.record(
                "requirements.missing",
                zh=f"任务 {task.id} 缺需求回答：{list(missing)}，尝试澄清。",
                en=f"Task {task.id} is missing requirement answers: {list(missing)}; attempting clarification.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            ok, clarify_reason = self._clarify_task_requirements(task)
            if not ok:
                self.operation_log.record(
                    "requirements.blocked",
                    zh=f"任务 {task.id} 需求未澄清，阻止执行：{clarify_reason}",
                    en=f"Task {task.id} requirements not clarified; execution blocked: {clarify_reason}",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                return StepRecord(
                    "needs_clarification", plan, task.id,
                    reason=clarify_reason,
                    gap_details=(StructuredGap(
                        text=clarify_reason,
                        category="requirement",
                        key_node_ref=task.key_node_id,
                        acceptance=task.done_when,
                        task_id=task.id,
                        source="task_requirement",
                    ),),
                )
        active_plan = self._activate(plan, task)
        if active_plan != plan:
            plan = self.store.save(
                active_plan, actor="driver", note=f"start {task.id}")
        self.operation_log.record(
            "step.start",
            zh=f"开始执行任务 {task.id}（{task.title or task.id}），当前 plan revision {plan.revision}。",
            en=f"Started task {task.id} ({task.title or task.id}); plan revision is {plan.revision}.",
            rollback_zh=self._rollback_hint(revision_before_step)[0],
            rollback_en=self._rollback_hint(revision_before_step)[1],
        )
        task = self._task(plan, task.id)
        request = StepRequest(
            root=self.root, plan=plan, task=task,
            window=project_window(plan), source_task=self._source_task(),
            requirements=self._answered_requirements(task),
            retention_signals=self._retention_signals(plan),
        )
        self._runtime_event(
            "round.start",
            {
                "task_title": task.title,
                "verify": task.verify,
                "done_when": task.done_when,
                "key_node_id": getattr(task, "key_node_id", ""),
            },
            round=round_no, plan_revision=plan.revision,
            task_id=task.id, source="driver.step",
        )
        outcome = self.executor(request)
        self._record_hitl_shadow(task, outcome)
        self._save_source_history(task, outcome)
        source_history = self._source_history_path(task.id)
        source_history_rel = ""
        if source_history.is_file():
            try:
                source_history_rel = str(source_history.relative_to(self.root))
            except ValueError:
                source_history_rel = str(source_history)
        self._runtime_event(
            "artifact.delta",
            artifact_delta(
                outcome, self.root, source_history=source_history_rel),
            round=round_no, plan_revision=plan.revision,
            task_id=task.id, source="executor",
        )
        self.decision_tokens += max(0, int(outcome.tokens_used))
        self._persist_decisions()
        if not outcome.ok:
            if "HITL pending" in (outcome.note or ""):
                self.operation_log.record(
                    "step.hitl_pending",
                    zh=(
                        f"任务 {task.id} 执行前 HITL 审批待处理："
                        f"{outcome.note}"),
                    en=(
                        f"Task {task.id} has a pending pre-execution HITL "
                        f"approval: {outcome.note}"),
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                return StepRecord(
                    "human_review_needed", plan, task.id,
                    reason=outcome.note,
                )
            self.operation_log.record(
                "step.failed",
                zh=f"执行任务 {task.id} 失败：{outcome.note or 'executor failed'}。",
                en=f"Task {task.id} execution failed: {outcome.note or 'executor failed'}.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return StepRecord(
                "failed", plan, task.id,
                reason=outcome.note or "executor failed",
            )
        if not outcome.evidence:
            self.operation_log.record(
                "step.failed",
                zh=f"执行任务 {task.id} 返回成功但没有 evidence，不能标记完成。",
                en=f"Task {task.id} reported success without evidence; not marked done.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return StepRecord(
                "failed", plan, task.id,
                reason="executor returned no evidence",
            )
        gate = run_layer(
            self.manifest, "step", self.root,
            changed_paths=outcome.changed_paths,
        )
        self._runtime_event(
            "gate.run",
            gate_payload(
                gate, source="driver.step",
                changed_paths=outcome.changed_paths),
            round=round_no, plan_revision=plan.revision,
            task_id=task.id, source="driver.step",
        )
        if not gate.passed:
            self.operation_log.record(
                "step.gate_failed",
                zh=f"任务 {task.id} 的步骤门禁未通过，未标记完成。",
                en=f"Step gate failed for task {task.id}; not marked done.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return StepRecord(
                "gate_failed", plan, task.id, gate=gate,
                reason="step gate failed",
            )
        new_decisions, decision_conflict = self._merge_outcome_decisions(
            outcome.decisions)
        if decision_conflict:
            self.operation_log.record(
                "decision.conflict",
                zh=(
                    f"执行器产出的决策 id 与已有决策内容冲突："
                    f"{decision_conflict}。"),
                en=(
                    "Executor-produced decision id conflicts with an "
                    f"existing decision: {decision_conflict}."),
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return StepRecord(
                "failed", plan, task.id, gate=gate,
                reason=decision_conflict,
            )
        tasks = tuple(
            replace(item, status="done",
                    evidence=(*item.evidence, *outcome.evidence))
            if item.id == task.id else item
            for item in plan.tasks
        )
        updated = self._refresh_now(replace(plan, tasks=tasks))
        all_done = all(item.status == "done" for item in updated.tasks)
        effective_mode = self._effective_review_mode(plan)
        review = None
        key_node_completed = False
        key_node_event = None
        save_approval = None
        node = self._current_key_node(updated) if plan.key_nodes else None
        if (effective_mode == "key_node" and node is not None
                and self._key_node_complete(updated)):
            node_changed = self._key_node_changed_paths(
                updated, node, outcome.changed_paths)
            key_node_gate = run_layer(
                self.manifest, "milestone", self.root,
                changed_paths=node_changed,
            )
            self._runtime_event(
                "gate.run",
                gate_payload(
                    key_node_gate, source="driver.key_node",
                    changed_paths=node_changed),
                round=round_no, plan_revision=plan.revision,
                task_id=task.id, source="driver.key_node",
            )
            if not key_node_gate.passed:
                self.operation_log.record(
                    "key_node.gate_failed",
                    zh=f"关键节点 {node.id} 全量门禁未通过；任务 {task.id} 保持 active。",
                    en=f"Key node {node.id} full gate failed; task {task.id} remains active.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                return StepRecord(
                    "gate_failed", plan, task.id, gate=key_node_gate,
                    reason=f"key node {node.id} full gate failed",
                )
            if self.reviewer is not None:
                self._write_pending_review(plan, task, outcome)

                def _key_node_observer(kind, payload):
                    self._runtime_event(
                        kind, payload, round=round_no,
                        plan_revision=plan.revision, task_id=task.id,
                        source="o4.review",
                    )

                try:
                    review = run_checkpoint_review(
                        self.manifest, self.root,
                        node_id=node.id,
                        node_kind="key_node",
                        plan_revision=plan.revision,
                        reviewer=self.reviewer, layer="milestone",
                        trigger="key_node_done",
                        changed_paths=node_changed,
                        task_context=(
                            f"关键节点：{node.id} {node.title}\n"
                            f"验收判据：{list(node.done_when)}\n"
                            f"节点任务：{[item.id for item in updated.tasks if item.key_node_id == node.id]}\n"
                            f"最后任务：{task.title}\n验证：{task.verify}"
                        ),
                        evidence_paths=self._key_node_evidence_paths(
                            updated, node, node_changed),
                        review_id=(
                            f"R-{node.id}-{plan.revision}-{time.time_ns()}"),
                        observer=_key_node_observer,
                        gate_result=key_node_gate,
                    )
                except Exception as exc:
                    self.review_queue.add_failed(
                        task.id, plan.revision, str(exc))
                    self.operation_log.record(
                        "key_node.review_failed",
                        zh=f"关键节点 {node.id} 的独立审查失败：{exc}",
                        en=f"Independent review failed for key node {node.id}: {exc}",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    return StepRecord(
                        "review_failed", plan, task.id,
                        gate=key_node_gate,
                        reason=f"key node review failed: {exc}",
                    )
                self.review_queue.auto_resolve(
                    task.id, plan.revision, "review_failed",
                    "review returned a report",
                )
                self.operation_log.record(
                    "key_node.review",
                    zh=f"关键节点 {node.id} 的独立审查 verdict={review.report.get('verdict')}。",
                    en=f"Independent review verdict={review.report.get('verdict')} for key node {node.id}.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                if review.report.get("verdict") != "PROCEED":
                    if review.report.get("verdict") == "REVERT":
                        rolled = self.rollback_tasks((task.id,))
                        self.operation_log.record(
                            "source.rollback",
                            zh=f"审查 verdict=REVERT，回滚任务 {task.id} 的源码：restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
                            en=f"Review verdict=REVERT; rolled back source for task {task.id}: restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
                            rollback_zh=self._rollback_hint(plan.revision)[0],
                            rollback_en=self._rollback_hint(plan.revision)[1],
                        )
                        if not rolled.conflicts:
                            self._pending_review_path().unlink(missing_ok=True)
                    else:
                        self.review_queue.add_blocked(
                            task.id, plan.revision, review.report,
                            reason=(
                                "key node review verdict: "
                                f"{review.report.get('verdict')}"),
                        )
                    return StepRecord(
                        "review_blocked", plan, task.id,
                        gate=key_node_gate, review=review.report,
                        reason=(
                            "key node review verdict: "
                            f"{review.report.get('verdict')}"),
                    )
                if review.report.get("human_required"):
                    self.review_queue.add_blocked(
                        task.id, plan.revision, review.report,
                        reason="key node review human_required",
                    )
                    return StepRecord(
                        "human_review_needed", plan, task.id,
                        gate=key_node_gate, review=review.report,
                        reason="key node review human_required",
                    )
            approval = (
                f"o4-review:{review.report.get('review_id')}"
                if review is not None
                else f"driver:key_node_done:{node.id}:{plan.revision}"
            )
            updated, completed_id, next_id = self._advance_key_node(updated)
            key_node_completed = True
            save_approval = approval
            key_node_event = {
                "key_node": completed_id,
                "next_key_node": next_id,
                "review_id": (
                    review.report.get("review_id")
                    if review is not None else None),
                "approval": approval,
            }
            self.operation_log.record(
                "key_node.done",
                zh=f"关键节点 {completed_id} 已完成；下一关键节点：{next_id or '（无，全部完成）'}；审批来源：{approval}。",
                en=f"Key node {completed_id} completed; next key node: {next_id or '(none, all done)'}; approval: {approval}.",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            all_done = all(item.status == "done" for item in updated.tasks)
        else:
            should_review = self.reviewer is not None and (
                effective_mode == "every_step"
                or (effective_mode == "milestone" and all_done))
            if should_review:
                milestone_done = effective_mode == "milestone" and all_done
                reasons = review_triggers(ReviewTriggerInput(
                    marked_done=not milestone_done,
                    milestone_done=milestone_done,
                ))
                review_trigger = ",".join(reasons) or "marked_done"
                self._write_pending_review(plan, task, outcome)
                review_layer = (
                    "step" if effective_mode == "every_step" else "milestone")

                def _review_observer(kind, payload):
                    self._runtime_event(
                        kind, payload, round=round_no,
                        plan_revision=plan.revision, task_id=task.id,
                        source="o4.review",
                    )

                try:
                    review = run_checkpoint_review(
                        self.manifest, self.root,
                        node_id=task.id,
                        node_kind=(
                            "milestone" if milestone_done else "key_node"),
                        plan_revision=plan.revision,
                        reviewer=self.reviewer, layer=review_layer,
                        trigger=review_trigger,
                        changed_paths=outcome.changed_paths,
                        task_context=(
                            f"任务：{task.title}\n"
                            f"验收判据：{task.done_when}\n"
                            f"验证：{task.verify}"
                        ),
                        evidence_paths=review_evidence_paths(
                            self.root, task, outcome.changed_paths),
                        review_id=(
                            f"R-{task.id}-{plan.revision}-{time.time_ns()}"),
                        observer=_review_observer,
                        gate_result=(
                            gate if effective_mode == "every_step" else None),
                    )
                except Exception as exc:  # fail closed; never mark done on a bad review
                    self.review_queue.add_failed(
                        task.id, plan.revision, str(exc))
                    self.operation_log.record(
                        "step.review_failed",
                        zh=f"任务 {task.id} 的独立审查失败：{exc}",
                        en=f"Independent review failed for task {task.id}: {exc}",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    return StepRecord(
                        "review_failed", plan, task.id, gate=gate,
                        reason=f"review failed: {exc}",
                    )
                self.review_queue.auto_resolve(
                    task.id, plan.revision, "review_failed",
                    "review returned a report",
                )
                self.operation_log.record(
                    "step.review",
                    zh=f"任务 {task.id} 的独立审查 verdict={review.report.get('verdict')}。",
                    en=f"Independent review verdict={review.report.get('verdict')} for task {task.id}.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                if review.report.get("verdict") != "PROCEED":
                    if review.report.get("verdict") == "REVERT":
                        rolled = self.rollback_tasks((task.id,))
                        self.operation_log.record(
                            "source.rollback",
                            zh=f"审查 verdict=REVERT，回滚任务 {task.id} 的源码：restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
                            en=f"Review verdict=REVERT; rolled back source for task {task.id}: restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
                            rollback_zh=self._rollback_hint(plan.revision)[0],
                            rollback_en=self._rollback_hint(plan.revision)[1],
                        )
                        if not rolled.conflicts:
                            self._pending_review_path().unlink(missing_ok=True)
                    else:
                        self.review_queue.add_blocked(
                            task.id, plan.revision, review.report,
                            reason=(
                                "review verdict: "
                                f"{review.report.get('verdict')}"),
                        )
                    return StepRecord(
                        "review_blocked", plan, task.id, gate=gate,
                        review=review.report,
                        reason=(
                            "review verdict: "
                            f"{review.report.get('verdict')}"),
                    )
                if review.report.get("human_required"):
                    self.review_queue.add_blocked(
                        task.id, plan.revision, review.report,
                        reason="review human_required",
                    )
                    return StepRecord(
                        "human_review_needed", plan, task.id,
                        gate=gate, review=review.report,
                        reason="review human_required",
                    )
        irreversible_decisions = [
            decision for decision in (
                *self.decision_queue.open_records(),
                *outcome.decisions,
            )
            if is_irreversible_decision(decision)
        ]
        if irreversible_decisions:
            changed = tuple(dict.fromkeys((
                *outcome.changed_paths,
                *sorted(self.decision_artifacts),
            )))
            irreversible_gate = run_layer(
                self.manifest, "irreversible", self.root,
                changed_paths=changed,
            )
            self._runtime_event(
                "gate.run",
                gate_payload(
                    irreversible_gate, source="driver.irreversible",
                    changed_paths=changed),
                round=round_no, plan_revision=plan.revision,
                task_id=task.id, source="driver.irreversible",
            )
            if not irreversible_gate.passed:
                self.operation_log.record(
                    "decision.irreversible_gate_failed",
                    zh="存在不可逆决策，irreversible 层门禁未通过，未标记任务完成。",
                    en="Irreversible decisions exist and the irreversible gate failed; task not marked done.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                existing = {
                    record.id for record in self.decision_queue.records}
                for decision in new_decisions:
                    if decision.id not in existing:
                        self.decision_queue.add(decision)
                        existing.add(decision.id)
                self._persist_decisions()
                return StepRecord(
                    "gate_failed", plan, task.id,
                    gate=irreversible_gate,
                    review=review.report if review is not None else None,
                    reason="irreversible gate failed",
                )
            if self.reviewer is not None and self.full_auto is None:
                decision_summary = "; ".join(
                    f"{item.id}: {item.title} [reversibility="
                    f"{item.reversibility}, options="
                    f"{[option.id for option in item.options]}]"
                    for item in irreversible_decisions
                )

                def _irreversible_observer(kind, payload):
                    self._runtime_event(
                        kind, payload, round=round_no,
                        plan_revision=plan.revision, task_id=task.id,
                        source="o4.irreversible",
                    )

                try:
                    irreversible_review = run_checkpoint_review(
                        self.manifest, self.root,
                        node_id=",".join(
                            item.id for item in irreversible_decisions),
                        node_kind="irreversible_decision",
                        plan_revision=plan.revision,
                        reviewer=self.reviewer,
                        layer="irreversible",
                        trigger="irreversible",
                        changed_paths=changed,
                        task_context=(
                            "不可逆决策：" + decision_summary
                            + f"\n当前任务：{task.title}\n"
                            + f"验收判据：{task.done_when}"
                        ),
                        evidence_paths=review_evidence_paths(
                            self.root, task, changed),
                        review_id=(
                            f"R-irreversible-{plan.revision}-"
                            f"{time.time_ns()}"),
                        observer=_irreversible_observer,
                        gate_result=irreversible_gate,
                    )
                except Exception as exc:
                    self.operation_log.record(
                        "decision.irreversible_review_failed",
                        zh=f"不可逆决策独立审查失败：{type(exc).__name__}: {exc}。",
                        en=f"Irreversible decision independent review failed: {type(exc).__name__}: {exc}.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    return StepRecord(
                        "review_failed", plan, task.id,
                        gate=irreversible_gate,
                        reason=f"irreversible review failed: {exc}",
                    )
                review = irreversible_review
                self.operation_log.record(
                    "decision.irreversible_review",
                    zh=(
                        "不可逆决策独立审查 verdict="
                        f"{review.report.get('verdict')}。"),
                    en=(
                        "Irreversible decision independent review verdict="
                        f"{review.report.get('verdict')}."),
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                if review.report.get("verdict") != "PROCEED":
                    return StepRecord(
                        "review_blocked", plan, task.id,
                        gate=irreversible_gate,
                        review=review.report,
                        reason=(
                            "irreversible review verdict: "
                            f"{review.report.get('verdict')}"),
                    )
                if review.report.get("human_required"):
                    self._write_pending_review(plan, task, outcome)
                    self.review_queue.add_blocked(
                        task.id, plan.revision, review.report,
                        reason="irreversible review human_required")
                    return StepRecord(
                        "human_review_needed", plan, task.id,
                        gate=irreversible_gate,
                        review=review.report,
                        reason="irreversible review human_required",
                    )
        saved = self.store.save(
            updated, actor="driver",
            note=outcome.note or f"completed {task.id}",
            approval=save_approval,
        )
        if key_node_event is not None:
            self.store.append_event(
                "key_node.done", actor="driver",
                data={**key_node_event, "plan_revision": saved.revision},
            )
        self._pending_review_path().unlink(missing_ok=True)
        decision_answers = None
        self.decision_steps += 1
        self.decision_artifacts.update(outcome.changed_paths)
        for decision in new_decisions:
            self.decision_queue.add(decision)
        self._persist_decisions()
        trigger = self.decision_queue.trigger(
            steps=max(0, self.decision_steps - self.progress_steps_base),
            step_limit=self.decision_step_limit,
            artifacts=max(
                0, len(self.decision_artifacts)
                - self.progress_artifacts_base),
            artifact_limit=self.decision_artifact_limit,
            milestone_done=(
                (key_node_completed if plan.key_nodes else all_done)
                if self._progress_acceptance_configured() else False),
            budget_exhausted=(
                bool(self._budget_reason(updated))
                if self._progress_acceptance_configured() else False),
        )
        if trigger.kind != "none":
            if trigger.kind == "progress" and self.decision_reviewer is None:
                if not self.headless:
                    self.operation_log.record(
                        "decision.progress_needed",
                        zh=f"任务 {task.id} 后到达进度验收阈值，等待 progress reviewer。",
                        en=f"Progress review threshold reached after task {task.id}; waiting for progress reviewer.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    self._persist_decisions()
                    return StepRecord(
                        "progress_review_needed", saved, task.id, gate=gate,
                        review=review.report if review is not None else None,
                        reason=trigger.reason,
                    )
                self.operation_log.record(
                    "progress.assumed",
                    zh=f"headless：任务 {task.id} 后到达进度阈值，无待决策，继续执行。",
                    en=f"Headless: progress threshold reached after task {task.id}; no decision needed, continuing.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                self._reset_progress_bases()
                self._persist_decisions()
            elif self.decision_reviewer is None:
                if self.headless and trigger.kind == "batch":
                    package = self.decision_queue.package(trigger)
                    decision_answers = {}
                    for decision in package.decisions:
                        choice = decision.recommendation
                        self.decision_queue.resolve(
                            decision.id, choice, source="assume")
                        decision_answers[decision.id] = choice
                    append_assumed_decisions(
                        self.root / "ASK_QUEUE.md",
                        package.decisions, trigger.reason,
                    )
                    self.store.append_event(
                        "decision.assumed", actor="headless", data={
                            "trigger": trigger.kind,
                            "reason": trigger.reason,
                            "answers": decision_answers,
                        })
                    self.operation_log.record(
                        "decision.assumed",
                        zh=f"headless：任务 {task.id} 后用户不在场，按推荐路径 ASSUME：{decision_answers}。",
                        en=f"Headless: user unavailable after task {task.id}; assumed recommendations: {decision_answers}.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    self._persist_decisions()
                else:
                    self.operation_log.record(
                        "decision.review_needed",
                        zh=f"任务 {task.id} 后出现待决策项，等待决策 reviewer。",
                        en=f"Pending decisions after task {task.id}; waiting for decision reviewer.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    self._persist_decisions()
                    return StepRecord(
                        "decision_review_needed", saved, task.id, gate=gate,
                        review=review.report if review is not None else None,
                        reason=trigger.reason,
                    )
            else:
                package = self.decision_queue.package(trigger)
                irreversible = [
                    decision.id for decision in package.decisions
                    if is_irreversible_decision(decision)
                ]
                if irreversible:
                    self.operation_log.record(
                        "decision.irreversible_blocked",
                        zh=f"决策包含不可逆项，拒绝 decision_reviewer 自动解决：{irreversible}。",
                        en=f"Decision package contains irreversible items; refusing automatic resolution: {irreversible}.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    self._persist_decisions()
                    status = (
                        "progress_review_needed"
                        if trigger.kind == "progress"
                        else "decision_review_needed")
                    return StepRecord(
                        status, saved, task.id, gate=gate,
                        review=review.report if review is not None else None,
                        reason=(
                            trigger.reason
                            + "; irreversible decisions need human: "
                            + ", ".join(irreversible)),
                    )
                answers = dict(self.decision_reviewer(package) or {})
                decision_answers = {}
                overrides = []
                for decision in package.decisions:
                    choice = answers.get(decision.id, decision.recommendation)
                    self.decision_queue.resolve(
                        decision.id, choice, source="decision_reviewer")
                    decision_answers[decision.id] = choice
                    if choice != decision.recommendation:
                        overrides.append((decision, choice))
                event_kind = ("decision.progress_reviewed"
                              if trigger.kind == "progress" else "decision.reviewed")
                self.store.append_event(event_kind, actor="decision_reviewer", data={
                    "trigger": trigger.kind,
                    "reason": trigger.reason,
                    "answers": decision_answers,
                })
                self.operation_log.record(
                    "decision.reviewed",
                    zh=f"任务 {task.id} 后复核决策：{decision_answers}；触发={trigger.kind}，原因={trigger.reason}。",
                    en=f"Reviewed decisions after task {task.id}: {decision_answers}; trigger={trigger.kind}, reason={trigger.reason}.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                if trigger.kind == "progress":
                    self._reset_progress_bases()
                self._persist_decisions()
                if overrides:
                    reworked = saved
                    affected_ids: list[str] = []
                    for decision, choice in overrides:
                        outcome = apply_decision_rework(
                            reworked, decision, choice)
                        affected_ids.extend(outcome.affected_tasks)
                        if outcome.affected_tasks:
                            reworked = self.store.save(
                                outcome.plan, actor="driver",
                                note=f"decision rework {decision.id} -> {choice}",
                            )
                        self.store.append_event(
                            "decision.rework", actor="driver", data={
                                "decision_id": decision.id,
                                "choice": choice,
                                "affected_tasks": list(outcome.affected_tasks),
                                "affected_files": list(outcome.affected_files),
                                "scope": outcome.scope,
                                "reason": outcome.reason,
                            })
                        self.operation_log.record(
                            "decision.rework",
                            zh=f"用户否决决策 {decision.id} 改选 {choice}；返工任务 {list(outcome.affected_tasks)}，受影响文件 {list(outcome.affected_files)}；范围={outcome.scope}，原因={outcome.reason}。",
                            en=f"User overrode decision {decision.id} to {choice}; rework tasks {list(outcome.affected_tasks)}, files {list(outcome.affected_files)}; scope={outcome.scope}, reason={outcome.reason}.",
                            rollback_zh=self._rollback_hint(plan.revision)[0],
                            rollback_en=self._rollback_hint(plan.revision)[1],
                        )
                    if affected_ids:
                        rolled = self.rollback_tasks(tuple(affected_ids))
                        self.operation_log.record(
                            "source.rollback",
                            zh=f"用户否决后回滚源码任务 {list(affected_ids)}：restored={list(rolled.restored)}，conflicts={list(rolled.conflicts)}。",
                            en=f"Source rollback after user override for tasks {list(affected_ids)}: restored={list(rolled.restored)}, conflicts={list(rolled.conflicts)}.",
                            rollback_zh=self._rollback_hint(plan.revision)[0],
                            rollback_en=self._rollback_hint(plan.revision)[1],
                        )
                    self._persist_decisions()
                    self.operation_log.record(
                        "step.rework_required",
                        zh=f"任务 {task.id} 因用户否决需要返工，plan revision {reworked.revision}。",
                        en=f"Task {task.id} needs rework after user override; plan revision is {reworked.revision}.",
                        rollback_zh=self._rollback_hint(plan.revision)[0],
                        rollback_en=self._rollback_hint(plan.revision)[1],
                    )
                    return StepRecord(
                        "rework_required", reworked, task.id, gate=gate,
                        review=review.report if review is not None else None,
                        decisions=decision_answers,
                        reason=f"rework required: {decision.id}",
                    )
        self.operation_log.record(
            "step.done",
            zh=f"任务 {task.id} 完成，plan revision {saved.revision}；evidence={list(outcome.evidence)}。",
            en=f"Task {task.id} completed; plan revision is {saved.revision}; evidence={list(outcome.evidence)}.",
            rollback_zh=self._rollback_hint(plan.revision, outcome.changed_paths)[0],
            rollback_en=self._rollback_hint(plan.revision, outcome.changed_paths)[1],
        )
        self._persist_decisions()
        if self._replan_streak:
            self._replan_streak = 0
            self.store.append_event(
                "replan.reset", actor="driver",
                data={"reason": "step_ok"})
        return StepRecord(
            "ok", saved, task.id, gate=gate,
            review=review.report if review is not None else None,
            decisions=decision_answers,
            reason=outcome.note,
        )

    def submit_revise(
        self,
        reason: str,
        *,
        goal: str | None = None,
        done_when: Sequence[str] | None = None,
        approval: str | None = None,
        actor: str = "human",
    ) -> Plan:
        """Record a REVISE explanation; protected plan changes need approval."""
        if not self.store.exists():
            raise DriverError("没有 plan.md")
        reason = (reason or "").strip()
        if not reason:
            raise DriverError("REVISE 需要非空说明")
        plan = self.store.load()
        state = self.drift.initialize(plan)
        if state.status == LEVEL_HUMAN:
            raise DriverError(
                "当前为 human_reproject_required；请先 drift-reproject 重新立项")
        revised = plan
        if goal is not None or done_when is not None:
            revised = replace(
                plan,
                goal=plan.goal if goal is None else goal,
                done_when=(plan.done_when if done_when is None
                           else tuple(done_when)),
            )
        saved = (self.store.save(
            revised, actor=actor, note=reason, approval=approval)
            if revised != plan else plan)
        # Use the pre-save revision as the floor so an approved done_when
        # change made by this same revise counts as the first change.
        self.drift.record_revise(
            reason, plan.revision, plan=saved, source=actor)
        self.store.append_event(
            "drift.revise", actor=actor,
            data={"reason": reason, "plan_revision": saved.revision,
                  "approval": approval})
        source_note = "" if actor == "human" else f"（来源 {actor}）"
        self.operation_log.record(
            "drift.revise",
            zh=f"记录目标偏离 REVISE：{reason}（plan revision {saved.revision}）{source_note}。",
            en=f"Recorded goal-drift REVISE: {reason} (plan revision {saved.revision}){'' if actor == 'human' else f' by {actor}'}.",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return saved

    def _reset_progress_bases(self) -> None:
        self.progress_steps_base = self.decision_steps
        self.progress_artifacts_base = len(self.decision_artifacts)

    def reproject(self, reason: str, *, actor: str = "human",
                  approval: str | None = None) -> Plan:
        """Human accepts current plan as the new goal-drift baseline."""
        if not self.store.exists():
            raise DriverError("没有 plan.md")
        reason = (reason or "").strip()
        if not reason:
            raise DriverError("重新立项需要非空说明")
        plan = self.store.load()
        self.drift.initialize(plan)
        self.drift.reset_human(reason, plan)
        self.store.append_event(
            "drift.reproject", actor=actor,
            data={"reason": reason, "plan_revision": plan.revision,
                  "approval": approval})
        label_zh = ("人工重新立项" if actor == "human"
                    else f"自动重新立项（{actor}）")
        label_en = ("Human re-projected" if actor == "human"
                    else f"Auto re-projected ({actor})")
        self.operation_log.record(
            "drift.reproject",
            zh=f"{label_zh}并重置目标基线：{reason}（plan revision {plan.revision}）。",
            en=f"{label_en} and reset goal baseline: {reason} (plan revision {plan.revision}).",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return plan

    def _replan_count(self) -> int:
        if not self.store.exists():
            return 0
        return sum(
            1 for event in self.store.events()
            if event.kind == "replan.applied")

    def _load_replan_streak(self) -> int:
        if not self.store.exists():
            return 0
        streak = 0
        for event in self.store.events():
            if event.kind == "replan.applied":
                streak += 1
            elif event.kind == "replan.reset":
                streak = 0
        return streak

    def replan(self, *, reason: str = "big_step_done") -> ReplanOutcome:
        if self.short_planner is None:
            raise DriverError("没有 short_planner")
        if not self.store.exists():
            raise DriverError("没有 plan.md")
        plan = self.store.load()
        self._set_cost_context("replan", "", plan.revision)
        self.refresh_decision_basis()
        if any(task.status == "active" for task in plan.tasks):
            raise DriverError("有 active 任务时不能 short replan")
        unfinished = [task.id for task in plan.tasks
                      if task.status != "done"]
        if unfinished:
            raise DriverError(
                "replan 只允许在任务窗口全部 done 后调用；未完成任务："
                + ", ".join(unfinished))
        replan_count = self._replan_count()
        if self.max_replans is not None and replan_count >= self.max_replans:
            return ReplanOutcome(
                "budget_exhausted", plan, (),
                f"replan 次数上限 reached: {replan_count} >= "
                f"{self.max_replans}")
        if (self.max_replan_streak is not None
                and self._replan_streak >= self.max_replan_streak):
            return ReplanOutcome(
                "budget_exhausted", plan, (),
                f"连续 replan 次数上限 reached: "
                f"{self._replan_streak} >= {self.max_replan_streak}")
        window = project_window(plan)
        self.store.append_event(
            "window.projected", actor="driver",
            data={
                "reason": reason,
                "now": plan.now,
                "next": list(window.get("next") or ()),
                "window_task_ids": [
                    str(item.get("id"))
                    for item in (window.get("tasks") or ())
                    if isinstance(item, Mapping) and item.get("id")
                ],
                "total_tasks": len(plan.tasks),
                "current_key_node": plan.current_key_node,
            },
        )
        short = None
        last_gaps: tuple[str, ...] = ()
        for round_no in range(1, self._clarify_rounds + 1):
            short = self.short_planner(ShortPlanRequest(
                root=self.root, plan=plan, window=window,
                reason=reason, requirements_text=self._requirements_text(),
            ))
            if not short.gaps:
                break
            last_gaps = tuple(short.gaps)
            base_reason = "short planner reported gaps: " + "; ".join(last_gaps)
            if round_no >= self._clarify_rounds:
                return ReplanOutcome(
                    "needs_clarification", plan, last_gaps, base_reason,
                    gap_details=tuple(short.gap_details or ()))
            ok, clarify_reason = self._clarify_short_plan_gaps(
                plan, last_gaps, round_no)
            if not ok:
                return ReplanOutcome(
                    "needs_clarification", plan, last_gaps,
                    f"{base_reason}; clarify: {clarify_reason}",
                    gap_details=tuple(short.gap_details or ()),
                )
        assert short is not None
        if not short.tasks:
            if plan.key_nodes and not all(
                    node.status == "done" for node in plan.key_nodes):
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    "short planner returned no tasks while key nodes remain: "
                    + ", ".join(
                        f"{node.id}[{node.status}]"
                        for node in plan.key_nodes
                        if node.status != "done"),
                )
            return ReplanOutcome(
                "completed", plan, (), "short planner returned no more tasks")
        short_tasks = tuple(short.tasks)
        current_node = self._current_key_node(plan) if plan.key_nodes else None
        if plan.key_nodes:
            if current_node is None:
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    "没有 current_key_node，无法进行中规划")
            if short.key_node_id and short.key_node_id != current_node.id:
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    "short planner key_node_id "
                    f"{short.key_node_id!r} 与当前关键节点 "
                    f"{current_node.id!r} 不一致")
            bound: list[Task] = []
            for task in short_tasks:
                if task.key_node_id and task.key_node_id != current_node.id:
                    return ReplanOutcome(
                        "needs_clarification", plan, (),
                        f"short task {task.id} 属于其他关键节点 "
                        f"{task.key_node_id}，只能规划当前关键节点 "
                        f"{current_node.id}")
                if (not task.done_when
                        or task.done_when not in current_node.done_when):
                    return ReplanOutcome(
                        "needs_clarification", plan, (),
                        f"short task {task.id} 的 done_when 不属于当前关键节点 "
                        f"{current_node.id}：{task.done_when!r}")
                bound.append(replace(task, key_node_id=current_node.id))
            short_tasks = tuple(bound)
            covered = {
                task.done_when for task in plan.tasks
                if task.key_node_id == current_node.id
                and task.status == "done" and task.done_when
            }
            planned = {task.done_when for task in short_tasks
                       if task.done_when}
            missing = [
                criterion for criterion in current_node.done_when
                if criterion not in covered | planned
            ]
            if missing:
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    "中规划未覆盖当前关键节点验收判据："
                    + ", ".join(missing))
        done = tuple(task for task in plan.tasks if task.status == "done")
        done_ids = {task.id for task in done}
        new_task_ids = [task.id for task in short_tasks]
        if any(not task_id.strip() for task_id in new_task_ids):
            raise DriverError("short plan task id 不能为空")
        if len(set(new_task_ids)) != len(new_task_ids):
            raise DriverError("short plan task id 不能重复")
        new_ids = {task.id for task in short_tasks}
        if done_ids & new_ids:
            raise DriverError("short plan 与已完成任务 id 冲突")
        unmapped = self.drift.unmapped_tasks(plan, short_tasks)
        if unmapped:
            details = "; ".join(
                f"{task.id} done_when={task.done_when!r}"
                for task in short_tasks if task.id in unmapped
            )
            message = (
                "short plan 任务 done_when 未命中已批准集合："
                + details + "；需要 REVISE 或审批"
            )
            self.store.append_event(
                "drift.proposal_unmapped", actor="driver",
                data={"tasks": list(unmapped), "reason": message})
            self.operation_log.record(
                "drift.proposal_unmapped",
                zh=f"目标偏离：{message}",
                en=f"Goal drift proposal rejected: {message}",
                rollback_zh=self._rollback_hint(plan.revision)[0],
                rollback_en=self._rollback_hint(plan.revision)[1],
            )
            return ReplanOutcome("revise_required", plan, (), message)
        req_text = self._requirements_text()
        missing_refs: list[str] = []
        for task in short_tasks:
            for ref in task.requirement_refs:
                data = (
                    t9_requirements.fields(req_text, ref)
                    if req_text else None)
                if data is None or not str(data.get("answer") or "").strip():
                    missing_refs.append(f"{task.id}:{ref}")
        if missing_refs:
            self.store.append_event(
                "replan.requirements_missing", actor="driver",
                data={"missing": missing_refs})
            return ReplanOutcome(
                "needs_clarification", plan, (),
                "short plan 引用了未回答需求：" + ", ".join(missing_refs))
        big_step = (
            self._key_node_label(current_node)
            if plan.key_nodes and current_node is not None
            else (short.big_step or plan.big_step)
        )
        updated = replace(
            plan, tasks=done + short_tasks,
            big_step=big_step,
            done_when=tuple(dict.fromkeys((
                *plan.done_when,
                *(task.done_when for task in short_tasks
                  if task.done_when),
            ))),
            now=short.now, next=tuple(short.next),
            blocked=tuple(short.blocked), parked=tuple(short.parked),
        )
        if plan.key_nodes:
            updated = self._refresh_now(updated)
        validate_dag(updated)
        reviewed = False
        if self.replan_reviewer is not None:
            review_request = ReplanReviewRequest(
                root=self.root, plan=plan, reason=reason, window=window,
                big_step=updated.big_step, tasks=short_tasks,
                key_node_id=plan.current_key_node,
                new_task_ids=tuple(task.id for task in short_tasks),
            )
            try:
                verdict = self.replan_reviewer(review_request)
            except Exception as exc:
                self.operation_log.record(
                    "replan.review_failed",
                    zh=f"short replan 审查失败：{type(exc).__name__}: {exc}。",
                    en=f"Short replan review failed: {type(exc).__name__}: {exc}.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    f"replan reviewer failed: {exc}")
            if isinstance(verdict, Mapping):
                approved = bool(
                    verdict.get("approved")
                    or verdict.get("proceed")
                    or verdict.get("verdict") == "PROCEED")
                review_note = str(verdict.get("reason") or "")
            else:
                approved = bool(verdict)
                review_note = ""
            if not approved:
                self.store.append_event(
                    "replan.rejected", actor="driver",
                    data={
                        "reason": reason,
                        "new_task_ids": [
                            task.id for task in short_tasks],
                        "review_reason": review_note,
                    },
                )
                self.operation_log.record(
                    "replan.rejected",
                    zh=f"short replan 未通过审查：{review_note or '未说明原因'}。",
                    en=f"Short replan rejected: {review_note or 'no reason'}.",
                    rollback_zh=self._rollback_hint(plan.revision)[0],
                    rollback_en=self._rollback_hint(plan.revision)[1],
                )
                return ReplanOutcome(
                    "needs_clarification", plan, (),
                    "replan reviewer rejected"
                    + (f": {review_note}" if review_note else ""))
            reviewed = True
            self.store.append_event(
                "replan.reviewed", actor="driver",
                data={
                    "reason": reason,
                    "new_task_ids": [task.id for task in short_tasks],
                    "review_reason": review_note,
                },
            )
        saved = self.store.save(
            updated, actor="driver", note=f"short replan: {reason}")
        self._add_planner_decisions(
            short.decisions, source="short_planner")
        self.refresh_decision_basis(self._basis_observations(saved))
        old_task_ids = {task.id for task in plan.tasks}
        new_task_ids = {task.id for task in short_tasks}
        old_refs = {
            ref for task in plan.tasks for ref in task.requirement_refs}
        new_refs = {
            ref for task in short_tasks for ref in task.requirement_refs}
        scope_diff = {
            "added_tasks": sorted(new_task_ids - old_task_ids),
            "removed_tasks": sorted(old_task_ids - new_task_ids),
            "big_step_changed": plan.big_step != updated.big_step,
            "key_node_changed": (
                plan.current_key_node != updated.current_key_node),
            "added_requirement_refs": sorted(new_refs - old_refs),
            "added_done_when": sorted({
                task.done_when for task in short_tasks
                if task.done_when
            } - set(plan.done_when)),
        }
        scope_changed = bool(
            scope_diff["added_tasks"]
            or scope_diff["removed_tasks"]
            or scope_diff["big_step_changed"]
            or scope_diff["key_node_changed"]
            or scope_diff["added_requirement_refs"]
            or scope_diff["added_done_when"])
        self.store.append_event(
            "replan.applied", actor="driver",
            data={
                "reason": reason,
                "old_big_step": plan.big_step,
                "new_big_step": updated.big_step,
                "old_next": list(plan.next),
                "new_next": list(short.next),
                "previous_task_ids": [
                    task.id for task in plan.tasks],
                "new_task_ids": [task.id for task in short_tasks],
                "key_node_id": plan.current_key_node,
                "window_task_ids": [
                    str(item.get("id"))
                    for item in (window.get("tasks") or ())
                    if isinstance(item, Mapping) and item.get("id")
                ],
                "replan_count": replan_count + 1,
                "scope_changed": scope_changed,
                "scope_diff": scope_diff,
                "reviewed": reviewed,
            },
        )
        self._replan_streak += 1
        self.operation_log.record(
            "plan.replan",
            zh=f"短程重规划完成：新大步骤 {updated.big_step or '未命名'}，新任务 {[t.id for t in short_tasks]}；plan revision {saved.revision}。",
            en=f"Short replan completed: new big step {updated.big_step or 'unnamed'}, new tasks {[t.id for t in short_tasks]}; plan revision {saved.revision}.",
            rollback_zh=self._rollback_hint(plan.revision)[0],
            rollback_en=self._rollback_hint(plan.revision)[1],
        )
        return ReplanOutcome("ready", saved)

    def _full_auto_recover(self, *, status: str, reason: str,
                           plan: Plan, record: StepRecord | None = None
                           ) -> bool:
        """Ask the opt-in T22 controller to recover one stop; fail closed."""
        controller = self.full_auto
        if controller is None:
            return False
        try:
            if not controller.handles(status):
                return False
            outcome = controller.recover(
                self, status=status, reason=reason, plan=plan,
                record=record)
        except Exception as exc:  # noqa: BLE001 - never bypass the stop
            self.operation_log.record(
                "fullauto.error",
                zh=(f"T22 全自动恢复出错（{type(exc).__name__}: {exc}），"
                    "保持原停止状态。"),
                en=(f"T22 full-auto recovery failed "
                    f"({type(exc).__name__}: {exc}); keeping the stop state."),
            )
            try:
                self.store.append_event(
                    "fullauto.error", actor="t22_fullauto",
                    data={"status": status,
                          "error": f"{type(exc).__name__}: {exc}"},
                )
            except Exception:
                pass
            return False
        return bool(getattr(outcome, "applied", False))

    def _note_full_auto_progress(self) -> None:
        controller = self.full_auto
        if controller is None:
            return
        note = getattr(controller, "note_progress", None)
        if not callable(note):
            return
        try:
            note()
        except Exception as exc:  # noqa: BLE001 - progress bookkeeping only
            self.operation_log.record(
                "fullauto.error",
                zh=(f"T22 全自动进度记录失败"
                    f"（{type(exc).__name__}: {exc}）。"),
                en=(f"T22 full-auto progress note failed "
                    f"({type(exc).__name__}: {exc})."),
            )

    def _run_impl(self, *, max_steps: int = 1) -> RunResult:
        if max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        records: list[StepRecord] = []
        completed_steps = 0
        while completed_steps < max_steps:
            current = self.store.load()
            if all(task.status == "done" for task in current.tasks) \
                    and self.short_planner is not None:
                replanned = self.replan(reason="window_exhausted")
                if replanned.status == "completed":
                    return RunResult(
                        "completed", replanned.plan, tuple(records),
                        replanned.reason)
                if replanned.status != "ready":
                    replan_record = StepRecord(
                        replanned.status, replanned.plan,
                        reason=replanned.reason,
                        gap_details=tuple(
                            getattr(replanned, "gap_details", ()) or ()),
                    )
                    if self._full_auto_recover(
                            status=replanned.status,
                            reason=replanned.reason,
                            plan=replanned.plan,
                            record=replan_record):
                        continue
                    return RunResult(
                        replanned.status, replanned.plan, tuple(records),
                        replanned.reason,
                        gap_details=tuple(
                            getattr(replanned, "gap_details", ()) or ()))
                self._note_full_auto_progress()
            record = self.run_step()
            records.append(record)
            if record.status == "ok":
                completed_steps += 1
                self._note_full_auto_progress()
                continue
            if self._full_auto_recover(
                    status=record.status, reason=record.reason,
                    plan=record.plan, record=record):
                continue
            break
        plan = self.store.load()
        reason = ""
        last_status = records[-1].status if records else ""
        if last_status not in ("", "ok", "idle"):
            # A pending review/decision/progress stop must not be hidden by
            # an all-done plan (tasks may have been committed before the stop).
            status = last_status
            reason = records[-1].reason
        elif all(task.status == "done" for task in plan.tasks):
            if not self.is_plan_complete(plan):
                status = "needs_replan"
                reason = "all tasks done; next key node needs mid-planning"
            else:
                status = (
                    "completed" if self.short_planner is None
                    else "needs_replan")
                if status == "needs_replan":
                    reason = "all current tasks done; short planner needed"
        elif self._budget_reason(plan):
            status = "budget_exhausted"
            reason = self._budget_reason(plan)
        else:
            status = "running"
        return RunResult(
            status, plan, tuple(records), reason,
            gap_details=(
                getattr(records[-1], "gap_details", ())
                if records else ()
            ))

    def run(self, *, max_steps: int = 1) -> RunResult:
        result = self._run_impl(max_steps=max_steps)
        # Persist the terminal-derived receipt before returning.  The receipt
        # is deterministic and can also be backfilled by run_receipt.ensure.
        write_receipt(self.root, status=result.status)
        return result
