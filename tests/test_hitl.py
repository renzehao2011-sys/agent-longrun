"""V11-T22-HITL: modes, risk review, exact authorization and lifecycle."""
from __future__ import annotations

import json

import pytest

import t15_human
from gate_adapter import GateManifest
from hitl import (
    HitlError,
    HitlGate,
    HitlPolicy,
    HitlStore,
    OperationRequest,
    RiskReviewError,
    classify_operation,
    make_operation_authorizer,
    operation_hash,
)
from hitl_risk_reviewer import (
    _extract_json_object,
    make_no_tool_risk_reviewer,
)
from human_queue import collect_human_items
from plan_state import Plan, PlanStore, Task
from t15_driver import StepOutcome, T15Driver
from t15_runtime import build_t15_runtime
from core.worker import Worker


def _write(path="src/a.py"):
    return OperationRequest(
        "file.write", {"path": path}, side_effect="local", reversible=True)


def _read(path="src/a.py"):
    return OperationRequest(
        "file.observe", {"path": path}, side_effect="none")


def _verify(command=("pytest", "-q")):
    return OperationRequest(
        "command.verify", {"command": list(command)},
        side_effect="local", reversible=True)


def _allow(risk="R1"):
    return {
        "protocol": "hitl-risk-review-v1", "decision": "allow",
        "risk": risk, "reason": "scoped and safe", "conditions": [],
        "unknowns": [], "scope": {},
    }


def _reviewer(decision="allow", risk="R1"):
    def review(_payload):
        return {
            "protocol": "hitl-risk-review-v1", "decision": decision,
            "risk": risk, "reason": "test decision", "conditions": [],
            "unknowns": [], "scope": {},
        }
    return review


def test_risk_classification_fails_closed(tmp_path):
    policy = HitlPolicy()
    assert classify_operation(tmp_path, _read(), policy)[0] == "R0"
    assert classify_operation(tmp_path, _write(), policy)[0] == "R1"
    assert classify_operation(tmp_path, _verify(), policy)[0] == "R2"
    assert classify_operation(
        tmp_path, _write(".env"), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, _write("../outside.py"), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, OperationRequest(
            "file.write", {"path": "src/a.py"}, side_effect="local",
            reversible=False), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, OperationRequest(
            "file.write", {"path": "src/a.py"}, side_effect="external",
            reversible=True), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, OperationRequest("unknown.tool"), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, _verify(("bash", "-c", "rm -rf .")), policy)[0] == "R3"
    assert classify_operation(
        tmp_path, _read(".env"), policy)[0] == "R3"


def test_worker_authorize_blocks_write_before_side_effect(tmp_path):
    path = tmp_path / "src" / "a.py"
    path.parent.mkdir()
    path.write_text("old\n", encoding="utf-8")
    calls = []

    def authorize(kind, params):
        calls.append((kind, dict(params)))
        raise PermissionError("HITL blocked")

    worker = Worker(tmp_path, ["src/**"], authorize=authorize)
    with pytest.raises(PermissionError, match="HITL blocked"):
        worker.act("src/a.py", "new\n")
    assert path.read_text(encoding="utf-8") == "old\n"
    assert calls[0][0] == "file.write"
    assert calls[0][1]["path"] == "src/a.py"
    assert len(calls[0][1]["content_sha256"]) == 64


def test_worker_authorize_blocks_verify_before_subprocess(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    calls = []

    def authorize(kind, params):
        calls.append((kind, dict(params)))
        raise PermissionError("HITL blocked")

    worker = Worker(tmp_path, ["src/**"], authorize=authorize)
    with pytest.raises(PermissionError, match="HITL blocked"):
        worker.verify(["tests/test_a.py"])
    assert calls[0][0] == "command.verify"
    assert "pytest" in calls[0][1]["command"]


def test_off_mode_is_noop_and_blocks_hard_redlines(tmp_path):
    gate = HitlGate(tmp_path, mode="off")
    assert gate.require(_write()).status == "allowed"
    assert gate.require(_read(".env")).status == "blocked"
    assert not (tmp_path / "hitl").exists()


def test_shadow_mode_records_without_authorization(tmp_path):
    gate = HitlGate(tmp_path, mode="shadow", run_id="r", epoch="e")
    observed = gate.observe(_write())
    assert observed.status == "shadowed" and observed.risk == "R1"
    assert gate.require(_write()).status == "shadowed"
    records = HitlStore(tmp_path).list_requests()
    assert records and all(
        record["status"] == "shadowed" for record in records)
    assert all(record["authorization"] is None for record in records)
    assert HitlStore(tmp_path).pending_requests() == []


def test_t15_shadow_hook_records_changed_paths(tmp_path):
    gate = HitlGate(tmp_path, mode="shadow", run_id="r", epoch="e")
    store = PlanStore(tmp_path)
    store.save(Plan(
        plan_id="P1", goal="g", done_when=("D1",), revision=1, now="",
        budget={"rounds": 1},
        tasks=(Task("T1", status="pending",
                    verify="pytest tests/test_a.py -q", done_when="D1"),),
    ), actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("verify:PASS(1.000)",),
            changed_paths=("src/a.py",),
            post_images=(("src/a.py", b"x"),)),
        hitl_shadow=gate,
    )
    assert driver.run(max_steps=1).status == "completed"
    records = HitlStore(tmp_path).list_requests()
    assert {record["kind"] for record in records} == {
        "file.write", "command.verify"}
    assert {record["risk"] for record in records} == {"R1", "R2"}
    assert all(record["status"] == "shadowed" for record in records)


def test_runtime_hitl_shadow_flag_creates_shadow_gate(tmp_path):
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda system, user, budget: {"text": "{}"},
        hitl_shadow=True)
    gate = runtime.driver.hitl_shadow
    assert gate is not None and gate.mode == "shadow"
    assert (tmp_path / "hitl" / "run.json").is_file()


def test_runtime_hitl_mode_ask_and_resume_attach_same_epoch(tmp_path):
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda system, user, budget: {"text": "{}"},
        hitl_mode="ask", headless=True)
    assert runtime.hitl_gate is not None
    assert runtime.hitl_gate.mode == "ask"
    assert runtime.hitl_gate.unattended is True
    runtime2 = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda system, user, budget: {"text": "{}"},
        hitl_mode="ask", hitl_resume=True, headless=True)
    assert runtime2.hitl_gate.run_id == runtime.hitl_gate.run_id
    assert runtime2.hitl_gate.epoch == runtime.hitl_gate.epoch


def test_interactive_authorizer_approves_pending_operation(tmp_path):
    gate = HitlGate(tmp_path, mode="ask", run_id="interactive-1")
    seen = []

    def approver(outcome, operation):
        seen.append((outcome.request_id, operation.kind))
        return True

    authorize = make_operation_authorizer(gate, approver=approver)
    authorize("file.write", {"path": "src/a.py"})
    assert seen and seen[0][1] == "file.write"
    records = HitlStore(tmp_path).list_requests()
    assert records[0]["status"] == "consumed"


def test_interactive_authorizer_denial_keeps_request_id(tmp_path):
    gate = HitlGate(tmp_path, mode="ask", run_id="interactive-2")
    authorize = make_operation_authorizer(
        gate, approver=lambda outcome, operation: False)
    with pytest.raises(PermissionError, match="request_id="):
        authorize("file.write", {"path": "src/a.py"})


def test_write_approval_is_bound_to_content_hash(tmp_path):
    store = HitlStore(tmp_path)
    gate = HitlGate(
        tmp_path, mode="ask", store=store,
        run_id="content-hash", epoch="epoch-hash")
    first = OperationRequest(
        "file.write",
        {"path": "src/a.py", "content_sha256": "hash-old"},
        side_effect="local", reversible=True)
    outcome = gate.require(first)
    assert outcome.status == "pending"
    store.approve(outcome.request_id, reason="checked old content")
    second = OperationRequest(
        "file.write",
        {"path": "src/a.py", "content_sha256": "hash-new"},
        side_effect="local", reversible=True)
    next_outcome = gate.require(second)
    assert next_outcome.status == "pending"
    assert next_outcome.request_id != outcome.request_id


def test_ask_mode_exact_one_time_authorization(tmp_path):
    store = HitlStore(tmp_path)
    gate = HitlGate(
        tmp_path, mode="ask", store=store, run_id="run-1", epoch="epoch-1")
    first = gate.require(_write())
    assert first.status == "pending" and first.request_id
    store.approve(first.request_id, reason="human checked")
    allowed = gate.require(_write())
    assert allowed.status == "allowed"
    assert allowed.authorization["granted_by"] == "user"
    assert store.get(first.request_id)["status"] == "consumed"
    second = gate.require(_write())
    assert second.status == "pending"
    assert second.request_id != first.request_id


def test_auto_and_full_modes_use_independent_review(tmp_path):
    seen = []
    auto = HitlGate(
        tmp_path / "auto", mode="auto", run_id="r", epoch="e",
        reviewer=lambda payload: (seen.append(payload) or _allow("R1")))
    assert auto.require(_write()).status == "allowed"
    r2 = auto.require(_verify())
    assert r2.status == "pending"
    assert len(seen) == 1
    assert auto.require(_read(".env")).status == "blocked"
    assert len(seen) == 1

    full = HitlGate(
        tmp_path / "full", mode="full", run_id="r", epoch="e",
        reviewer=lambda payload: _allow("R2"))
    assert full.require(_verify()).status == "allowed"
    assert full.require(_read(".env")).status == "blocked"


def test_auto_reviewer_fail_closed_and_unattended_block(tmp_path):
    bad = HitlGate(
        tmp_path / "bad", mode="auto", run_id="r", epoch="e",
        reviewer=lambda payload: {"protocol": "nope"})
    assert bad.require(_write()).status == "blocked"

    def boom(_payload):
        raise RuntimeError("review timeout")

    failing = HitlGate(
        tmp_path / "failing", mode="auto", run_id="r", epoch="e",
        reviewer=boom)
    assert failing.require(_write()).status == "blocked"

    unattended = HitlGate(
        tmp_path / "unattended", mode="auto", run_id="r", epoch="e",
        unattended=True, reviewer=_reviewer("ask_human"))
    outcome = unattended.require(_write())
    assert outcome.status == "blocked"
    assert "unattended" in outcome.reason
    assert HitlGate(
        tmp_path / "none", mode="auto", run_id="r", epoch="e").require(
            _write()).status == "blocked"


def test_reviewer_scope_escalation_requires_human(tmp_path):
    gate = HitlGate(
        tmp_path, mode="full", run_id="r", epoch="e",
        reviewer=lambda payload: _allow("R2"))
    outcome = gate.require(_write())
    assert outcome.status == "pending"


def test_expiry_revoke_and_restart_invalidate_auth(tmp_path):
    clock = [1000.0]
    store = HitlStore(tmp_path)
    gate = HitlGate(
        tmp_path, mode="ask", store=store, run_id="r", epoch="e1",
        now=lambda: clock[0])
    pending = gate.require(_write())
    store.approve(pending.request_id, reason="ok", now=clock[0])
    clock[0] = 1301.0
    expired = gate.require(_write())
    assert expired.status == "pending"
    assert store.get(pending.request_id)["status"] == "expired"

    revoked = gate.require(_write())
    store.approve(revoked.request_id, reason="ok", now=clock[0])
    store.revoke(revoked.request_id, reason="no longer allowed", now=clock[0])
    assert store.get(revoked.request_id)["status"] == "revoked"
    interrupted = gate.require(_write())
    assert interrupted.status == "pending"
    restarted = HitlGate(
        tmp_path, mode="ask", store=store, run_id="r", epoch="e2",
        now=lambda: clock[0])
    assert store.get(interrupted.request_id)["status"] == "expired"
    assert restarted.require(_write()).status == "pending"


def test_cli_list_approve_revoke_and_modify(tmp_path, capsys):
    store = HitlStore(tmp_path)
    gate = HitlGate(
        tmp_path, mode="ask", store=store, run_id="r", epoch="e")
    pending = gate.require(_write("src/a.py"))
    assert any(item.kind == "hitl" for item in collect_human_items(tmp_path))
    assert t15_human.main([
        "hitl-list", "--root", str(tmp_path), "--json",
    ]) == 0
    assert pending.request_id in capsys.readouterr().out
    assert t15_human.main([
        "hitl-approve", "--root", str(tmp_path),
        "--id", pending.request_id, "--reason", "ok",
    ]) == 0
    assert "approved" in capsys.readouterr().out
    assert gate.require(_write("src/a.py")).status == "allowed"
    amended = gate.require(_write("src/b.py"))
    assert t15_human.main([
        "hitl-modify", "--root", str(tmp_path),
        "--id", amended.request_id,
        "--params-json", '{"path":"src/c.py"}',
    ]) == 0
    new_id = capsys.readouterr().out.split("hitl amended: ", 1)[1].split()[0]
    assert new_id != amended.request_id
    assert store.get(amended.request_id)["status"] == "revoked"
    assert gate.require(_write("src/c.py")).status == "pending"
    assert t15_human.main([
        "hitl-revoke", "--root", str(tmp_path),
        "--id", new_id, "--reason", "stop",
    ]) == 0
    assert store.get(new_id)["status"] == "revoked"


def test_no_tool_reviewer_adapter_is_strict():
    good = _allow("R1")
    calls = []

    def call(system, user, budget):
        calls.append((system, user, budget))
        return {"text": json.dumps(good)}

    reviewer = make_no_tool_risk_reviewer(call, "fake-model")
    assert reviewer({"operation": {"kind": "file.write"}})["decision"] == "allow"
    assert calls and "没有工具" in calls[0][0]
    with pytest.raises(RiskReviewError):
        _extract_json_object("not json")
    with pytest.raises(RiskReviewError):
        _extract_json_object('{"protocol":"hitl-risk-review-v1"}')
    with pytest.raises(RiskReviewError):
        _extract_json_object(json.dumps({
            **good, "decision": "allow", "risk": "R3"}))
