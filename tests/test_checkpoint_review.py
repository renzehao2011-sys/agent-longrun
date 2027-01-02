"""O4: key-node triggers, full-gate-then-review, protocol validation, archive."""
from __future__ import annotations

import json
import sys

import pytest

from checkpoint_review import (
    ReviewTriggerInput,
    ReviewValidationError,
    review_triggers,
    run_checkpoint_review,
    validate_review_report,
)
from gate_adapter import Gate, GateManifest


def _report(*, review_id="R1", gate_status="pass", verdict="PROCEED",
            severity="blocker", finding=False, readonly=True,
            assumption="intact"):
    findings = []
    if finding:
        findings.append({
            "id": "F1", "category": "correctness", "severity": severity,
            "location": "src/a.py#/add", "wrong": "负数顺序错误",
            "why": "先计算后校验", "fix": "入口先校验负数",
            "reverify": "pytest tests/test_a.py::test_negative",
            "evidence_refs": ["test:abc"],
            "related_decision": "D2",
        })
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": review_id,
        "reviewer": {"model": "stub", "session": "s1", "readonly": readonly},
        "node": {"id": "M1", "kind": "milestone", "plan_revision": 1},
        "gate": {"status": gate_status, "evidence_refs": ["gate:1"]},
        "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
        "findings": findings,
        "preserve": [],
        "assumption_check": [{
            "decision_id": "D1", "basis_ref": "D1",
            "status": assumption, "note": "检查",
        }],
        "not_reviewed": [], "unverified": [],
        "human_required": False,
        "verdict": verdict,
        "summary": "检查完成",
    }


def test_review_triggers_cover_supported_key_nodes_only():
    assert review_triggers(ReviewTriggerInput(marked_done=True)) == (
        "marked_done",)
    assert review_triggers(ReviewTriggerInput(milestone_done=True)) == (
        "milestone",)
    assert review_triggers(ReviewTriggerInput(key_node_done=True)) == (
        "key_node_done",)
    assert review_triggers(ReviewTriggerInput(irreversible=True)) == (
        "irreversible",)
    assert review_triggers(ReviewTriggerInput()) == ()
    # Key-node completion and irreversible decision package are now real T15
    # events; other unreachable early-draft conditions remain absent.
    assert set(ReviewTriggerInput.__dataclass_fields__) == {
        "marked_done", "milestone_done", "key_node_done", "irreversible"}


def test_report_requires_structure_and_gate_consistency():
    report = _report()
    assert validate_review_report(report, gate_passed=True) is report
    with pytest.raises(ReviewValidationError, match="不一致"):
        validate_review_report(_report(gate_status="fail"), gate_passed=True)
    with pytest.raises(ReviewValidationError, match="readonly"):
        validate_review_report(_report(readonly=False))
    with pytest.raises(ReviewValidationError, match="不能是 PROCEED"):
        validate_review_report(_report(finding=True), gate_passed=True)
    with pytest.raises(ReviewValidationError, match="不能是 PROCEED"):
        validate_review_report(
            _report(gate_status="fail", verdict="PROCEED"), gate_passed=False)
    with pytest.raises(ReviewValidationError, match="invalidated"):
        validate_review_report(
            _report(assumption="invalidated"), gate_passed=True)


def test_driver_runs_gate_before_reviewer_and_archives(tmp_path):
    manifest = GateManifest(gates=(
        Gate("ok", (sys.executable, "-c", "print('ok')")),
    ))
    seen = []

    def reviewer(request):
        seen.append(request)
        assert request.layer == "milestone"
        assert request.gate.results[0].passed
        return _report()

    outcome = run_checkpoint_review(
        manifest, tmp_path,
        node_id="M1", node_kind="milestone", plan_revision=1,
        reviewer=reviewer, trigger="marked_done",
        evidence_paths=("tests/test_a.py",),
        context_paths=("src/context.py",),
    )
    assert outcome.report["review_id"] == "R1"
    assert seen[0].trigger == "marked_done"
    assert seen[0].evidence_paths == ("tests/test_a.py",)
    assert seen[0].context_paths == ("src/context.py",)
    path = tmp_path / "reviews" / "R1.json"
    assert outcome.archive_path == path and path.is_file()
    archived = json.loads(path.read_text(encoding="utf-8"))
    assert archived["report"]["verdict"] == "PROCEED"
    assert archived["gate_results"][0]["name"] == "ok"


def test_failed_gate_cannot_proceed_and_bad_report_not_archived(tmp_path):
    manifest = GateManifest(gates=(
        Gate("bad", (sys.executable, "-c", "import sys; sys.exit(2)")),
    ))
    with pytest.raises(ReviewValidationError, match="gate.status"):
        run_checkpoint_review(
            manifest, tmp_path,
            node_id="M1", node_kind="milestone", plan_revision=1,
            reviewer=lambda request: _report(),
        )
    assert not (tmp_path / "reviews").exists() or not list(
        (tmp_path / "reviews").glob("*.json"))

    outcome = run_checkpoint_review(
        manifest, tmp_path,
        node_id="M1", node_kind="milestone", plan_revision=1,
        reviewer=lambda request: _report(
            gate_status="fail", verdict="BLOCK"),
    )
    assert outcome.report["verdict"] == "BLOCK"
    assert (tmp_path / "reviews" / "R1.json").is_file()


def test_existing_review_archive_is_never_overwritten(tmp_path):
    manifest = GateManifest(gates=(
        Gate("ok", (sys.executable, "-c", "print('ok')")),
    ))
    first = run_checkpoint_review(
        manifest, tmp_path,
        node_id="M1", node_kind="milestone", plan_revision=1,
        reviewer=lambda request: _report(review_id="R-fixed"),
        review_id="R-fixed",
    )
    original = first.archive_path.read_bytes()
    with pytest.raises(FileExistsError):
        run_checkpoint_review(
            manifest, tmp_path,
            node_id="M1", node_kind="milestone", plan_revision=1,
            reviewer=lambda request: _report(
                review_id="R-fixed", verdict="BLOCK", finding=True),
            review_id="R-fixed",
        )
    assert first.archive_path.read_bytes() == original
