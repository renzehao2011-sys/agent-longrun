"""PLAN-AMBIG-1: stable stop/decision reason types.

This module is intentionally dependency-free so T15/T22/planning adapters can
share the same status vocabulary without import cycles.  The authoritative
classification and priority table lives in docs/AMBIGUITY_DECISION_MAP.md.
"""
from __future__ import annotations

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
