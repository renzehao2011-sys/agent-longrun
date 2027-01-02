"""OBS-RUNTIME-LOG: per-round gate/review/artifact JSONL audit log."""
from __future__ import annotations

import hashlib
import json
import sys

from cost_ledger import CostLedger
from gate_adapter import Gate, GateManifest
from plan_state import Plan, PlanStore, Task
from runtime_log import RuntimeLog
from t15_driver import StepOutcome, T15Driver


def _plan() -> Plan:
    return Plan(
        plan_id="P1", goal="g", done_when=("D1",), budget={"rounds": 3},
        tasks=(Task("T1", title="t", status="pending",
                    verify="pytest tests/test_a.py", done_when="D1"),),
    )


def _report(*, verdict="PROCEED", gate_status="pass"):
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": "R1",
        "reviewer": {"model": "stub-reviewer", "session": "s1",
                     "readonly": True},
        "node": {"id": "T1", "kind": "key_node", "plan_revision": 1},
        "gate": {"status": gate_status, "evidence_refs": ["gate:1"]},
        "artifacts": [
            {"path": "src/a.py", "content_hash": "sha256:x"}],
        "findings": [{
            "id": "F1", "category": "correctness", "severity": "minor",
            "location": "src/a.py", "wrong": "minor issue",
            "why": "test", "fix": "adjust", "reverify": "pytest -q",
            "evidence_refs": ["test:1"],
        }],
        "preserve": [],
        "assumption_check": [],
        "not_reviewed": [],
        "unverified": [],
        "human_required": False,
        "verdict": verdict,
        "summary": "checked",
    }


def _outcome(*, changed=("src/a.py", "src/new.py", "src/old.py")):
    return StepOutcome(
        ok=True, evidence=("verify:PASS(1.000)",),
        changed_paths=tuple(changed),
        pre_images=(("src/a.py", b"old"), ("src/old.py", b"old")),
        post_images=(
            ("src/a.py", b"new"), ("src/new.py", b"new"),
            ("src/old.py", None),
        ),
        note="api_key=SECRET-NOTE",
    )


def _driver(tmp_path, *, manifest, reviewer, outcome):
    store = PlanStore(tmp_path)
    store.save(_plan(), actor="seed")
    ledger = CostLedger(tmp_path, run_id="run-rt")
    return T15Driver(
        tmp_path, store, manifest,
        lambda request: outcome,
        reviewer=reviewer,
        cost_ledger=ledger,
    )


def test_runtime_log_records_round_artifacts_gates_and_review(tmp_path):
    manifest = GateManifest(gates=(
        Gate("unit", (sys.executable, "-c", "print('ok')"),
             scope=("src/**",)),
    ))
    driver = _driver(
        tmp_path, manifest=manifest,
        reviewer=lambda request: _report(), outcome=_outcome())
    record = driver.run_step()
    assert record.status == "ok"
    events = RuntimeLog(tmp_path).events()
    kinds = [event["event"] for event in events]
    assert "round.start" in kinds
    # every_step review reuses the driver's step gate result (no duplicate run)
    assert kinds.count("gate.run") == 1
    assert "review.run" in kinds
    assert all(event["run_id"] == "run-rt" for event in events)
    assert all(event["round"] == 1 for event in events)
    assert all(event["task_id"] == "T1" for event in events)

    artifact = next(event for event in events
                    if event["event"] == "artifact.delta")
    data = artifact["data"]
    assert data["added"] == ["src/new.py"]
    assert data["modified"] == ["src/a.py"]
    assert data["deleted"] == ["src/old.py"]
    assert data["source_history"] == "source.history/T1.json"
    assert (tmp_path / data["source_history"]).is_file()
    by_path = {item["path"]: item for item in data["files"]}
    assert by_path["src/a.py"]["pre_sha256"] == hashlib.sha256(
        b"old").hexdigest()
    assert by_path["src/a.py"]["post_sha256"] == hashlib.sha256(
        b"new").hexdigest()
    assert "pre_sha256" not in by_path["src/new.py"]
    assert "post_sha256" not in by_path["src/old.py"]

    gate_events = [event for event in events
                   if event["event"] == "gate.run"]
    assert {event["source"] for event in gate_events} == {"driver.step"}
    gate = gate_events[0]["data"]["results"][0]
    assert gate["name"] == "unit" and gate["status"] == "pass"
    assert gate["exit_code"] == 0

    review = next(event for event in events
                  if event["event"] == "review.run")
    assert review["source"] == "o4.review"
    assert review["data"]["verdict"] == "PROCEED"
    assert review["data"]["reviewer"]["model"] == "stub-reviewer"
    assert review["data"]["findings"][0]["id"] == "F1"
    assert (tmp_path / "reviews" / "R1.json").is_file()
    assert review["data"]["archive_path"].endswith("reviews/R1.json")
    raw = (tmp_path / "runtime.events.jsonl").read_text(encoding="utf-8")
    assert "SECRET-NOTE" not in raw and "[REDACTED]" in raw


def test_runtime_log_records_failed_gate_without_review(tmp_path):
    manifest = GateManifest(gates=(
        Gate("bad", (sys.executable, "-c", "import sys; sys.exit(2)"),
             scope=("src/**",)),
    ))
    called = []
    outcome = _outcome(changed=("src/a.py",))
    driver = _driver(
        tmp_path, manifest=manifest,
        reviewer=lambda request: called.append(request) or _report(),
        outcome=outcome)
    record = driver.run_step()
    assert record.status == "gate_failed"
    assert called == []
    events = RuntimeLog(tmp_path).events()
    gate = next(event for event in events if event["event"] == "gate.run")
    assert gate["source"] == "driver.step"
    assert gate["data"]["passed"] is False
    assert gate["data"]["results"][0]["exit_code"] == 2
    assert not any(event["event"] == "review.run" for event in events)


def test_runtime_log_records_review_failure(tmp_path):
    manifest = GateManifest(gates=(
        Gate("ok", (sys.executable, "-c", "print('ok')"),
             scope=("src/**",)),
    ))

    def boom(request):
        raise RuntimeError("reviewer boom")

    driver = _driver(
        tmp_path, manifest=manifest, reviewer=boom,
        outcome=_outcome(changed=("src/a.py",)))
    record = driver.run_step()
    assert record.status == "review_failed"
    events = RuntimeLog(tmp_path).events()
    review = next(event for event in events
                  if event["event"] == "review.run")
    assert review["data"]["ok"] is False
    assert "reviewer boom" in review["data"]["error"]
    assert review["data"]["archive_path"] == ""


def test_runtime_log_can_be_disabled_and_reads_jsonl(tmp_path):
    log = RuntimeLog(tmp_path, enabled=False)
    assert log.event("gate.run", {"passed": True}) is None
    assert not (tmp_path / "runtime.events.jsonl").exists()
    log = RuntimeLog(tmp_path, run_id="r")
    log.event("gate.run", {"passed": True}, round=1, plan_revision=1,
              task_id="T1", source="test")
    events = log.events()
    assert len(events) == 1 and events[0]["run_id"] == "r"
    assert events[0]["task_id"] == "T1"
    assert json.loads((tmp_path / "runtime.events.jsonl").read_text(
        encoding="utf-8").splitlines()[0])["event"] == "gate.run"


def test_every_step_review_reuses_step_gate_result(tmp_path):
    marker = tmp_path / "gate-runs.txt"
    command = (
        sys.executable, "-c",
        f"from pathlib import Path; "
        f"Path({str(marker)!r}).open('a').write('x')",
    )
    manifest = GateManifest(gates=(
        Gate("counter", command, scope=("src/**",)),
    ))
    driver = _driver(
        tmp_path, manifest=manifest,
        reviewer=lambda request: _report(),
        outcome=_outcome(changed=("src/a.py",)))
    assert driver.run_step().status == "ok"
    assert marker.read_text(encoding="utf-8") == "x"
    events = RuntimeLog(tmp_path).events()
    assert [event["event"] for event in events].count("gate.run") == 1


def test_required_step_gate_without_match_is_logged_and_fails(tmp_path):
    manifest = GateManifest(
        gates=(Gate("full", (sys.executable, "-c", "print('ok')"),
                    scope=("**",), step=False),),
        step_requires_gate=True,
    )
    driver = _driver(
        tmp_path, manifest=manifest,
        reviewer=lambda request: _report(),
        outcome=_outcome(changed=("src/a.py",)))
    record = driver.run_step()
    assert record.status == "gate_failed"
    events = RuntimeLog(tmp_path).events()
    gate = next(event for event in events if event["event"] == "gate.run")
    assert gate["data"]["gate_count"] == 0
    assert gate["data"]["required_missing"] is True
    assert gate["data"]["no_matching_gates"] is True
