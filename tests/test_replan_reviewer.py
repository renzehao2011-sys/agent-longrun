import json
from pathlib import Path

import pytest

from plan_state import Plan, Task
from replan_reviewer import (
    ReplanReviewerOutputError,
    make_model_replan_reviewer,
    parse_replan_review_decision,
)
from t15_driver import ReplanReviewRequest


def _request():
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    return ReplanReviewRequest(
        root=Path("."), plan=plan, reason="window_exhausted",
        window={"tasks": [{"id": "T1"}]}, big_step="S2",
        tasks=(Task("T2", title="t2", verify="pytest -q",
                    done_when="D1"),),
        new_task_ids=("T2",),
    )


def test_replan_reviewer_parses_and_builds_prompt():
    assert parse_replan_review_decision(
        {"approved": True, "reason": "ok"}) == {
        "approved": True, "reason": "ok"}
    with pytest.raises(ReplanReviewerOutputError):
        parse_replan_review_decision({"reason": "no approved"})
    with pytest.raises(ReplanReviewerOutputError):
        parse_replan_review_decision("not json")


def test_model_replan_reviewer_uses_request_payload():
    seen = {}

    def call(system, user, budget):
        seen["system"] = system
        seen["user"] = user
        return {"text": json.dumps({"approved": True, "reason": "ok"})}

    reviewer = make_model_replan_reviewer(call=call)
    assert reviewer(_request()) == {"approved": True, "reason": "ok"}
    assert "short replan" in seen["user"]
    assert '"id": "T2"' in seen["user"]
    assert "approved" in seen["system"] or "approved" in seen["user"]
