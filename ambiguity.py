"""PLAN-AMBIG-1: stable stop/decision reason types.

This module is intentionally dependency-free so T15/T22/planning adapters can
share the same status vocabulary without import cycles.  The authoritative
classification and priority table lives in docs/AMBIGUITY_DECISION_MAP.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping


STEP_REASON_TYPES: dict[str, str] = {
    "needs_clarification": "requirements_unclear",
    "revise_required": "goal_drift_revise",
    "human_reproject_required": "goal_drift_human",
    "decision_review_needed": "decision_review_needed",
    "progress_review_needed": "progress_review_needed",
    "human_review_needed": "human_review_needed",
    "review_failed": "review_failed",
    "review_blocked": "review_blocked",
    "gate_failed": "gate_failed",
    "failed": "execution_failed",
    "budget_exhausted": "budget_exhausted",
    "rework_required": "decision_rework",
    "idle": "idle",
    "ok": "",
}

REPLAN_REASON_TYPES: dict[str, str] = {
    "needs_clarification": "midplan_clarification",
    "revise_required": "goal_drift_revise",
    "budget_exhausted": "replan_budget",
    "completed": "goal_complete",
    "ready": "",
}

PLANNING_REASON_TYPES: dict[str, str] = {
    "blocked": "planning_blocked",
    "rejected": "plan_rejected",
    "ready": "",
}

PREPARE_REASON_TYPES: dict[str, str] = dict(PLANNING_REASON_TYPES)

RUN_REASON_TYPES: dict[str, str] = {
    "completed": "goal_complete",
    "needs_replan": "midplan_needed",
    "running": "running",
    "budget_exhausted": "budget_exhausted",
    "failed": "execution_failed",
    "gate_failed": "gate_failed",
    "review_failed": "review_failed",
    "review_blocked": "review_blocked",
    "needs_clarification": "requirements_unclear",
    "revise_required": "goal_drift_revise",
    "human_reproject_required": "goal_drift_human",
    "decision_review_needed": "decision_review_needed",
    "progress_review_needed": "progress_review_needed",
}


def reason_type_for(status: str, mapping: Mapping[str, str],
                    explicit: str = "") -> str:
    """Return an explicit stable type, else the status mapping/fallback."""
    if explicit:
        return explicit
    return mapping.get(status, status)


def step_reason_type(status: str, explicit: str = "") -> str:
    return reason_type_for(status, STEP_REASON_TYPES, explicit)


def replan_reason_type(status: str, explicit: str = "") -> str:
    return reason_type_for(status, REPLAN_REASON_TYPES, explicit)


def planning_reason_type(status: str, explicit: str = "") -> str:
    return reason_type_for(status, PLANNING_REASON_TYPES, explicit)


def prepare_reason_type(status: str, explicit: str = "") -> str:
    return reason_type_for(status, PREPARE_REASON_TYPES, explicit)


def run_reason_type(status: str, explicit: str = "") -> str:
    return reason_type_for(status, RUN_REASON_TYPES, explicit)


# PLAN-AMBIG-2: structured ambiguity record and its three consumer views.
AMBIGUITY_KINDS = (
    "goal", "path", "state_observation", "state_recovery",
    "boundary", "acceptance", "priority",
)
CHOICES = ("auto", "independent_reviewer", "human")
GAP_CATEGORIES = (
    "requirement", "goal", "path", "state", "state_observation",
    "state_recovery", "boundary",
    "acceptance", "priority", "other", "unspecified",
)
CONDITION_BY_KIND = {
    "goal": "ambiguity",
    "path": "ambiguity",
    "state_observation": "unknown",
    "state_recovery": "ambiguity",
    "boundary": "authorization",
    "acceptance": "ambiguity",
    "priority": "ambiguity",
}


@dataclass(frozen=True)
class StructuredGap:
    """A typed planning/clarification gap bound to a task/key node/acceptance."""

    text: str
    category: str = "unspecified"
    key_node_ref: str = ""
    acceptance: str = ""
    task_id: str = ""
    source: str = ""

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("structured gap text 不能为空")
        if self.category not in GAP_CATEGORIES:
            raise ValueError(
                f"unknown gap category: {self.category!r}")
        if self.key_node_ref and (
                len(self.key_node_ref) > 64
                or not re.fullmatch(r"[\w.-]+", self.key_node_ref)):
            raise ValueError(
                f"invalid gap key_node_ref: {self.key_node_ref!r}")
        if self.task_id and (
                len(self.task_id) > 64
                or not re.fullmatch(r"[\w.-]+", self.task_id)):
            raise ValueError(f"invalid gap task_id: {self.task_id!r}")

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "category": self.category,
            "key_node_ref": self.key_node_ref,
            "acceptance": self.acceptance,
            "task_id": self.task_id,
            "source": self.source,
        }


@dataclass(frozen=True)
class AmbiguityCandidate:
    id: str
    summary: str
    consequence: str = ""
    rationale: str = ""
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("ambiguity candidate id 不能为空")
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("ambiguity candidate summary 不能为空")
        refs = self.evidence_refs
        if not isinstance(refs, tuple):
            object.__setattr__(self, "evidence_refs", tuple(refs or ()))
        if not self.rationale.strip() and not self.evidence_refs:
            raise ValueError(
                f"ambiguity candidate {self.id} 必须有 rationale 或 evidence_refs")


@dataclass(frozen=True)
class AmbiguityRecord:
    """One ambiguity/v1 decision point shared by human/subagent/gate views."""

    id: str
    kind: str
    decision_point: str
    question: str
    candidates: tuple[AmbiguityCandidate, ...]
    impact: str = "medium"
    reversibility: str = "local"
    required_authority: str = "auto"
    blocking: bool = False
    safe_default: str = ""
    evidence_refs: tuple[str, ...] = ()
    stop_status: str = "decision_review_needed"
    reason_type: str = ""
    recommended_option: str = ""
    recommendation_basis: str = ""
    source: str = ""

    def __post_init__(self) -> None:
        if not self.id.strip() or not self.decision_point.strip():
            raise ValueError("ambiguity id/decision_point 不能为空")
        if not self.question.strip():
            raise ValueError("ambiguity question 不能为空")
        if self.kind not in AMBIGUITY_KINDS:
            raise ValueError(f"unknown ambiguity kind: {self.kind!r}")
        candidates = tuple(self.candidates or ())
        if len(candidates) < 2:
            raise ValueError("ambiguity 至少需要两个可辩护候选")
        ids = [candidate.id for candidate in candidates]
        if len(set(ids)) != len(ids):
            raise ValueError("ambiguity candidate id 不能重复")
        if self.impact not in ("low", "medium", "high"):
            raise ValueError(f"unknown ambiguity impact: {self.impact!r}")
        if self.reversibility not in ("local", "module", "irreversible"):
            raise ValueError(
                f"unknown ambiguity reversibility: {self.reversibility!r}")
        if self.required_authority not in CHOICES:
            raise ValueError(
                f"unknown required_authority: {self.required_authority!r}")
        refs = self.evidence_refs
        if not isinstance(refs, tuple):
            object.__setattr__(self, "evidence_refs", tuple(refs or ()))
        if self.safe_default and self.safe_default not in ids:
            raise ValueError("safe_default 必须是已有候选 id")
        if self.recommended_option and self.recommended_option not in ids:
            raise ValueError("recommended_option 必须是已有候选 id")
        if (self.kind == "boundary" or self.reversibility == "irreversible") \
                and self.safe_default:
            raise ValueError("跨边界/不可逆歧义不能设置 safe_default")
        if not isinstance(candidates, tuple):
            object.__setattr__(self, "candidates", candidates)
        if not self.reason_type:
            object.__setattr__(
                self, "reason_type", step_reason_type(self.stop_status))


def condition_class(kind: str) -> str:
    """Map an ambiguity kind to unknown / authorization / ambiguity."""
    if kind not in AMBIGUITY_KINDS:
        raise ValueError(f"unknown ambiguity kind: {kind!r}")
    return CONDITION_BY_KIND[kind]


def route_ambiguity(record: AmbiguityRecord) -> str:
    """Pure routing helper; it does not execute or mutate a run."""
    if record.kind == "state_observation":
        return "observe"
    if record.kind == "boundary":
        return "authorization"
    if record.reversibility == "irreversible":
        return "human"
    if (record.required_authority == "human" or record.blocking
            or record.impact == "high"
            or record.kind == "state_recovery"):
        return "review"
    if (record.safe_default and record.impact == "low"
            and record.reversibility == "local"):
        return "assume"
    return "review"


def human_view(record: AmbiguityRecord) -> str:
    lines = [
        f"【需要决定】{record.decision_point}",
        record.question,
        "选项：",
    ]
    for candidate in record.candidates:
        line = f"- {candidate.id}: {candidate.summary}"
        if candidate.consequence:
            line += f"（结果：{candidate.consequence}）"
        lines.append(line)
    if record.recommended_option:
        lines.append(
            f"推荐：{record.recommended_option}"
            + (f"（{record.recommendation_basis}）"
               if record.recommendation_basis else ""))
    if record.safe_default:
        lines.append(f"可安全暂按：{record.safe_default}（可追溯返工）")
    if record.kind == "boundary" or record.reversibility == "irreversible":
        lines.append("注意：此决策涉及跨边界/不可逆操作，不能自动决定；"
                     f"需要 {record.required_authority} 决策。")
    elif record.required_authority != "auto":
        lines.append(f"需要：{record.required_authority}")
    if record.evidence_refs:
        lines.append("参考：" + ", ".join(record.evidence_refs))
    return "\n".join(lines)


def subagent_view(record: AmbiguityRecord) -> dict:
    return {
        "protocol": "ambiguity-subagent-v1",
        "id": record.id,
        "kind": record.kind,
        "decision_point": record.decision_point,
        "question": record.question,
        "candidates": [
            {
                "id": candidate.id,
                "summary": candidate.summary,
                "consequence": candidate.consequence,
                "rationale": candidate.rationale,
                "evidence_refs": list(candidate.evidence_refs),
            }
            for candidate in record.candidates
        ],
        "constraints": {
            "impact": record.impact,
            "reversibility": record.reversibility,
            "blocking": record.blocking,
            "required_authority": record.required_authority,
            "safe_default": record.safe_default,
        },
        "evidence_refs": list(record.evidence_refs),
        "allowed_actions": [
            "choose_existing", "request_evidence", "escalate",
        ],
        "cannot": [
            "add_option", "approve_boundary", "resolve_irreversible",
            "delegate_recursively",
        ],
        "output_schema": {
            "choice": "candidate id",
            "rationale": "证据/理由",
            "evidence_refs": ["..."],
            "escalate": False,
        },
    }


def gate_view(record: AmbiguityRecord) -> dict:
    return {
        "protocol": "ambiguity/gate-v1",
        "id": record.id,
        "kind": record.kind,
        "condition": condition_class(record.kind),
        "decision_point": record.decision_point,
        "blocking": record.blocking,
        "impact": record.impact,
        "reversibility": record.reversibility,
        "required_authority": record.required_authority,
        "safe_default": record.safe_default,
        "candidates": [
            {"id": candidate.id, "summary": candidate.summary}
            for candidate in record.candidates
        ],
        "evidence_refs": list(record.evidence_refs),
        "stop_status": record.stop_status,
        "reason_type": record.reason_type,
        "route": route_ambiguity(record),
    }


def ambiguity_from_decision(decision, *, kind: str = "path"
                            ) -> AmbiguityRecord:
    """Adapt an O6 DecisionRecord into the shared ambiguity record.

    This is a pure projection: it does not mutate the decision or execute
    anything.  DecisionRecord remains the persisted decision; the ambiguity
    record is the common human/subagent/gate view.
    """
    options = tuple(getattr(decision, "options", ()) or ())
    candidates = tuple(
        AmbiguityCandidate(
            id=str(option.id),
            summary=str(option.summary),
            consequence="; ".join((
                *(str(item) for item in (getattr(option, "pros", ()) or ())),
                *(str(item) for item in (getattr(option, "cons", ()) or ())),
            )),
            rationale=str(option.summary),
        )
        for option in options
    )
    refs = tuple(
        str(getattr(ref, "ref", "") or "")
        for ref in (getattr(decision, "confidence_basis", ()) or ())
        if getattr(ref, "ref", "")
    )
    critical = bool(getattr(decision, "critical", False))
    reversibility = str(getattr(decision, "reversibility", "local"))
    required_authority = (
        "human" if reversibility == "irreversible"
        else ("independent_reviewer" if critical else "auto")
    )
    if kind == "boundary":
        required_authority = "human"
    safe_default = (
        "" if critical or reversibility == "irreversible"
        or kind == "boundary"
        else str(getattr(decision, "recommendation", "") or "")
    )
    return AmbiguityRecord(
        id=str(getattr(decision, "id", "") or ""),
        kind=kind,
        decision_point=str(getattr(decision, "title", "") or ""),
        question=str(getattr(decision, "question", "") or ""),
        candidates=candidates,
        impact=str(getattr(decision, "impact", "medium")),
        reversibility=reversibility,
        required_authority=required_authority,
        blocking=critical,
        safe_default=safe_default,
        evidence_refs=refs,
        stop_status="decision_review_needed",
        reason_type="decision_review_needed",
        recommended_option=str(
            getattr(decision, "recommendation", "") or ""),
        recommendation_basis=str(
            getattr(decision, "confidence_summary", "") or ""),
        source=str(getattr(decision, "resolution_source", "") or ""),
    )
