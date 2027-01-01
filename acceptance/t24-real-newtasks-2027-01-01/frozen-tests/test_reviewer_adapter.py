"""Model-backed O4 reviewer: raw evidence prompt and JSON contract."""
from __future__ import annotations

import json
from dataclasses import replace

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
    assert "门禁 status=fail" in seen["system"]
    assert "若门禁 status=fail" in seen["user"]
    assert "minor" in seen["system"]
    assert "不要仅因此给" in seen["system"]
    assert "12000" in seen["user"]
    assert seen["budget"] == 2200


def test_model_reviewer_bad_json_raises(tmp_path):
    reviewer = make_model_reviewer(
        call=lambda *args: {"text": "no json"}, retries=0)
    with pytest.raises(ReviewerOutputError):
        reviewer(_request(tmp_path))


def test_model_reviewer_retries_bad_json_once(tmp_path):
    calls = {"n": 0}

    def call(*args):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"text": "no json"}
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    out = make_model_reviewer(call=call, retries=1)(_request(tmp_path))
    assert out["verdict"] == "PROCEED"
    assert calls["n"] == 2


def test_model_reviewer_retries_invalid_contract(tmp_path):
    bad = dict(REPORT, reviewer={"model": "x", "session": "s", "readonly": False})
    calls = {"n": 0}

    def call(*args):
        calls["n"] += 1
        return {"text": json.dumps(bad if calls["n"] == 1 else REPORT,
                                   ensure_ascii=False)}

    out = make_model_reviewer(call=call, retries=1)(_request(tmp_path))
    assert out["reviewer"]["readonly"] is True
    assert calls["n"] == 2


def test_model_reviewer_increases_budget_after_truncated_output(tmp_path):
    calls = []

    def call(system, user, budget):
        calls.append({"user": user, "budget": budget})
        if len(calls) == 1:
            return {"text": "", "finish_reason": "length"}
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "finish_reason": "stop",
        }

    out = make_model_reviewer(call=call, retries=1)(_request(tmp_path))
    assert out["verdict"] == "PROCEED"
    assert calls[0]["budget"] == 2200
    assert calls[1]["budget"] >= 8000
    assert "finish_reason=length" in calls[1]["user"]


def test_model_reviewer_accepts_complete_json_despite_length_finish(tmp_path):
    def call(system, user, budget):
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "finish_reason": "length",
        }

    out = make_model_reviewer(call=call, retries=0)(_request(tmp_path))
    assert out["verdict"] == "PROCEED"


def test_model_reviewer_uses_explicit_review_id_and_task_scope(tmp_path):
    seen = {}

    def call(system, user, budget):
        seen["user"] = user
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    request = replace(
        _request(tmp_path), review_id="R-fixed-id",
        task_context="任务：只改 T3 的 next_delay；其他缺陷范围外。",
    )
    out = make_model_reviewer(call=call)(request)
    assert out["review_id"] == "R-fixed-id"
    assert "只改 T3 的 next_delay" in seen["user"]


def test_model_reviewer_shows_read_only_test_evidence_separately(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8")
    seen = {}

    def call(system, user, budget):
        seen["user"] = user
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    request = replace(
        _request(tmp_path), evidence_paths=("tests/test_a.py",))
    make_model_reviewer(call=call)(request)
    assert "# 只读测试/验证证据" in seen["user"]
    assert "tests/test_a.py" in seen["user"]
    assert "assert f() == 2" in seen["user"]
    assert seen["user"].index("# 只读测试/验证证据") > seen["user"].index(
        "# 原始文件证据")


def test_model_reviewer_marks_missing_evidence_without_leaking_outside_files(
        tmp_path):
    (tmp_path / "secret.txt").write_text("TOP-SECRET", encoding="utf-8")
    seen = {}

    def call(system, user, budget):
        seen["user"] = user
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    request = replace(
        _request(tmp_path),
        evidence_paths=("tests/missing.py", "../secret.txt"))
    make_model_reviewer(call=call)(request)
    assert "tests/missing.py" in seen["user"]
    assert "../secret.txt" in seen["user"]
    assert "TOP-SECRET" not in seen["user"]


def test_model_reviewer_marks_long_source_as_truncated(tmp_path):
    request = _request(tmp_path)
    long_source = "\n".join(f"value_{i} = {i}" for i in range(3000))
    (tmp_path / "src" / "a.py").write_text(long_source, encoding="utf-8")
    seen = {}

    def call(system, user, budget):
        seen["user"] = user
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    make_model_reviewer(call=call)(request)
    assert '"truncated": true' in seen["user"]
    assert "value_2999" not in seen["user"]
