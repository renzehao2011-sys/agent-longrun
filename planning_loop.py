"""T15 initial planning front-end: T9 questioner/clarify -> plan -> gap check.

This is the first vertical slice of T9 -> T15 wiring. It does not execute a
plan: it asks, records answers, asks the planner for a framework/key nodes,
checks gaps, re-asks with plan/gaps, and finally asks the user to confirm the
plan framework. Execution belongs to the later T15 driver.

The callbacks intentionally match agent-pap's public T9 API:

    questioner(task, root, plan=..., gaps=...)
    clarifier(ir, root, conn, answerer=..., allow_assume=...,
              max_questions=...)

The long-range planner is injected; real model/plan.md/DAG work stays in T15.
Thresholds and model choice are caller configuration.
"""
from __future__ import annotations

import inspect
import pathlib
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from ambiguity import StructuredGap, planning_reason_type
from decision_gate import DecisionRecord
from plan_state import KeyNode, Task
from workflow import requirements as t9_requirements
from workflow.clarify import question_key

PLANNING_LOOP_VERSION = "t15-planning-v1"


@dataclass(frozen=True)
class PlanDraft:
    """A long-range plan candidate, before execution."""

    plan: str
    gaps: tuple[str, ...] = ()
    framework: str = ""
    key_nodes: tuple[str, ...] = ()
    key_node_specs: tuple[KeyNode, ...] = ()
    current_key_node: str = ""
    done_when: tuple[str, ...] = ()
    budget: Mapping[str, int] = field(default_factory=dict)
    plan_id: str = ""
    goal: str = ""
    constraints: tuple[str, ...] = ()
    big_step: str = ""
    now: str = ""
    next: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    parked: tuple[str, ...] = ()
    decisions: tuple[DecisionRecord, ...] = ()
    gap_details: tuple[StructuredGap, ...] = ()
    tasks: tuple[Task, ...] = ()


@dataclass(frozen=True)
class PlanningRound:
    round_no: int
    questions: tuple[dict[str, Any], ...] = ()
    clarify_ok: bool = True
    clarify_reason: str = ""
    asked: tuple[str, ...] = ()
    reused: tuple[str, ...] = ()
    assumed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    plan: PlanDraft | None = None


@dataclass(frozen=True)
class PlanningResult:
    """ready = gaps closed and user confirmed; blocked/rejected = do not execute."""

    status: str
    plan: PlanDraft | None = None
    rounds: tuple[PlanningRound, ...] = field(default_factory=tuple)
    reason: str = ""
    reason_type: str = ""

    def __post_init__(self) -> None:
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type",
                planning_reason_type(self.status))


def _ids(value: Any) -> tuple[str, ...]:
    return tuple(str(item) for item in (value or ()))


def _call_with_context(fn, *args, context=None, **kwargs):
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        params = {}
    if "context" in params:
        return fn(*args, context=context, **kwargs)
    return fn(*args, **kwargs)


def _draft_context(draft: PlanDraft) -> dict[str, Any]:
    return {
        "framework": draft.framework,
        "key_nodes": [
            {
                "id": node.id,
                "title": node.title,
                "done_when": list(node.done_when),
                "status": node.status,
            }
            for node in (getattr(draft, "key_node_specs", ()) or ())
        ],
        "legacy_key_nodes": list(draft.key_nodes),
        "current_key_node": getattr(draft, "current_key_node", ""),
        "tasks": [
            {
                "id": task.id,
                "title": task.title,
                "status": task.status,
                "done_when": task.done_when,
                "key_node_id": task.key_node_id,
                "verify": task.verify,
                "requirement_refs": list(task.requirement_refs),
                "assumes": list(getattr(task, "assumes", ())),
            }
            for task in draft.tasks
        ],
        "gaps": list(draft.gaps),
        "gap_details": [
            gap.to_dict()
            for gap in (getattr(draft, "gap_details", ()) or ())
        ],
        "plan": draft.plan,
    }


def _known_question_keys(root) -> set[tuple[str, str]]:
    try:
        path = pathlib.Path(root) / "REQUIREMENTS.md"
        if not path.is_file():
            return set()
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return set()
    keys: set[tuple[str, str]] = set()
    for anchor in t9_requirements.anchors(text):
        data = t9_requirements.fields(text, anchor) or {}
        if data.get("field") and data.get("question"):
            keys.add(question_key(
                str(data.get("field")), str(data.get("question"))))
    return keys


def _clarify_record(clarification: Any, round_no: int,
                    questions: Sequence[Mapping[str, Any]]) -> PlanningRound:
    return PlanningRound(
        round_no=round_no,
        questions=tuple(dict(question) for question in questions),
        clarify_ok=bool(getattr(clarification, "ok", False)),
        clarify_reason=str(getattr(clarification, "reason", "") or ""),
        asked=_ids(getattr(clarification, "asked", ())),
        reused=_ids(getattr(clarification, "reused", ())),
        assumed=_ids(getattr(clarification, "assumed", ())),
        missing=_ids(getattr(clarification, "missing", ())),
    )


def run_initial_planning(
    task: str,
    root: str | pathlib.Path,
    conn: Any,
    *,
    questioner: Callable[..., Sequence[Mapping[str, Any]]],
    clarifier: Callable[..., Any],
    planner: Callable[..., PlanDraft],
    confirm: Callable[[PlanDraft], bool],
    answerer: Callable[[Any], str | None] | None = None,
    allow_assume: bool = False,
    max_questions: int | None = None,
    max_total_questions: int | None = None,
    max_rounds: int = 3,
    base_ir: Mapping[str, Any] | None = None,
) -> PlanningResult:
    """Run the long-range initial planning loop.

    Round: questioner -> clarify -> planner -> gap check. If gaps remain,
    questioner receives the current plan and those gaps. When gaps are empty,
    ``confirm`` must accept the plan framework/key nodes before status=ready;
    there is no implicit approval. Execution is never started here.
    """
    if max_rounds < 1:
        raise ValueError("max_rounds must be >= 1")
    if max_questions is not None and max_questions < 1:
        raise ValueError("max_questions must be >= 1")
    if max_total_questions is not None and max_total_questions < 1:
        raise ValueError("max_total_questions must be >= 1")

    root = pathlib.Path(root)
    working_ir = dict(base_ir or {})
    current_plan = ""
    current_gaps: tuple[str, ...] = ()
    rounds: list[PlanningRound] = []
    context: dict[str, Any] = {
        "framework": "", "key_nodes": [], "current_key_node": "",
        "tasks": [], "gaps": [], "plan": "",
    }
    total_questions = 0
    seen_questions = _known_question_keys(root)

    for round_no in range(1, max_rounds + 1):
        raw = _call_with_context(
            questioner, task, root, plan=current_plan,
            gaps=current_gaps, context=context)
        questions = [dict(question) for question in (raw or ())]
        new_keys: list[tuple[str, str]] = []
        for question in questions:
            key = question_key(
                str(question.get("field") or ""),
                str(question.get("question") or ""))
            if key not in seen_questions and key not in new_keys:
                new_keys.append(key)
        if (max_total_questions is not None
                and total_questions + len(new_keys) > max_total_questions):
            record = PlanningRound(
                round_no=round_no,
                questions=tuple(dict(question) for question in questions),
                clarify_ok=False,
                clarify_reason="question budget exceeded",
            )
            rounds.append(record)
            return PlanningResult(
                "blocked", None, tuple(rounds),
                f"question budget exceeded: {total_questions} + "
                f"{len(new_keys)} > {max_total_questions}",
                reason_type="question_budget",
            )
        total_questions += len(new_keys)
        seen_questions.update(new_keys)
        round_ir = dict(working_ir)
        round_ir["ambiguity"] = questions

        clarification = clarifier(
            round_ir, root, conn,
            answerer=answerer,
            allow_assume=allow_assume,
            max_questions=max_questions,
        )
        record = _clarify_record(clarification, round_no, questions)
        if not record.clarify_ok:
            rounds.append(record)
            return PlanningResult(
                "blocked", None, tuple(rounds),
                record.clarify_reason or "clarification failed",
                reason_type="clarify_failed",
            )

        working_ir = dict(getattr(clarification, "ir", round_ir) or round_ir)
        draft = _call_with_context(
            planner, task, root,
            plan=current_plan, gaps=current_gaps,
            round_no=round_no, clarification=clarification,
            context=context,
        )
        if not isinstance(draft, PlanDraft):
            rounds.append(record)
            return PlanningResult(
                "blocked", None, tuple(rounds),
                "planner must return PlanDraft",
                reason_type="planner_invalid",
            )
        record = PlanningRound(
            round_no=record.round_no,
            questions=record.questions,
            clarify_ok=record.clarify_ok,
            clarify_reason=record.clarify_reason,
            asked=record.asked,
            reused=record.reused,
            assumed=record.assumed,
            missing=record.missing,
            plan=draft,
        )
        rounds.append(record)
        current_plan = draft.plan
        current_gaps = tuple(str(gap) for gap in draft.gaps)
        context = _draft_context(draft)

        if current_gaps:
            if round_no == max_rounds:
                return PlanningResult(
                    "blocked", None, tuple(rounds),
                    f"gaps remain after {max_rounds} round(s)",
                    reason_type="plan_gaps_remain",
                )
            continue
        if not current_plan.strip():
            return PlanningResult(
                "blocked", None, tuple(rounds),
                "planner returned an empty plan",
                reason_type="planner_empty_plan",
            )
        if not confirm(draft):
            return PlanningResult(
                "rejected", draft, tuple(rounds),
                "user did not confirm the long-range plan framework",
                reason_type="plan_not_confirmed",
            )
        return PlanningResult("ready", draft, tuple(rounds))

    # The loop always returns inside the final round when gaps remain.
    return PlanningResult(
        "blocked", None, tuple(rounds),
        f"gaps remain after {max_rounds} round(s)",
        reason_type="plan_gaps_remain",
    )
