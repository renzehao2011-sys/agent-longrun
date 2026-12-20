"""Model-backed O4 reviewer: raw evidence prompt and JSON contract."""
from __future__ import annotations

import json

import pytest

from checkpoint_review import ReviewRequest, validate_review_report
from gate_adapter import LayerResult
from reviewer_adapter import (
    ReviewerOutputError,
    make_model_reviewer,
)


REPORT = {
    "protocol": "checkpoint-review-v1",
    "review_id": "R1",
    "reviewer": {"model": "stub", "session": "independent", "readonly": True},
    "node": {"id": "M1", "kind": "milestone", "plan_revision": 2},
    "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
    "artifacts": [{
        "path": "src/a.py", "content_hash": "sha256:abc",
        "change": "修改", "task_ids": ["T1"], "evidence_refs": ["diff:1"],
    }],
    "findings": [],
    "preserve": [],
    "assumption_check": [],
    "not_reviewed": [],
    "unverified": [],
    "human_required": False,
    "verdict": "PROCEED",
    "summary": "没有发现阻断问题",
}


def _request(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")
    return ReviewRequest(
        root=tmp_path, node_id="M1", node_kind="milestone",
        plan_revision=2, layer="milestone", trigger="marked_done",
        gate=LayerResult(
            layer="milestone", requires_review=False, results=()),
        changed_paths=("src/a.py",),
    )


def test_model_reviewer_prompt_has_raw_evidence_and_parses_report(tmp_path):
    seen = {}

    def call(system, user, budget):
        seen.update(system=system, user=user, budget=budget)
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    reviewer = make_model_reviewer(call=call)
    out = reviewer(_request(tmp_path))
    assert validate_review_report(out, gate_passed=True) is out
    assert "src/a.py" in seen["user"]
    assert "content_excerpt" in seen["user"]
    assert "sha256:" in seen["user"]
    assert "只读" in seen["system"] and "PROCEED" in seen["system"]
    assert "test-evidence" in seen["system"]
    assert "test-evidence" in seen["user"]
    assert seen["budget"] == 2200


def test_model_reviewer_bad_json_raises(tmp_path):
    reviewer = make_model_reviewer(call=lambda *args: {"text": "no json"})
    with pytest.raises(ReviewerOutputError):
        reviewer(_request(tmp_path))
