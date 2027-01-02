"""PLAN-DECISION-1: planner decisions, assumes, runtime guard and basis."""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import dataclass, field, replace

import pytest

from decision_gate import (
    BasisRef,
    DecisionRecord,
    Option,
    review_trigger,
)
from decision_rework import apply_decision_rework
from core.executor import make_step_executor
from core.protocol import build_response
from gate_adapter import Gate, GateManifest
from plan_state import Plan, PlanStore, Task
from planner_adapter import PlannerOutputError, parse_initial_plan
from planning_loop import PlanDraft
from runtime_log import RuntimeLog
from t15_driver import StepOutcome, T15Driver
from workflow import requirements as t9_requirements


@dataclass
class FakeClarify:
    ok: bool = True
    ir: dict = field(default_factory=lambda: {
        "ambiguity": [], "requirements": {}})
    reason: str = ""
    asked: tuple[str, ...] = ()
    reused: tuple[str, ...] = ()
    assumed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


def _decision(**overrides):
    data = dict(
        id="D1",
        title="选择实现路径",
        question="走 A 还是 B？",
        options=(Option("A", "路径 A"), Option("B", "路径 B")),
        recommendation="A",
        impact="high",
        mode="blocking",
        reversibility="local",
    )
    data.update(overrides)
    return DecisionRecord(**data)


def _review_report(request):
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": request.review_id,
        "reviewer": {"model": "stub", "session": "s1", "readonly": True},
        "node": {
            "id": request.node_id, "kind": request.node_kind,
            "plan_revision": request.plan_revision,
        },
        "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
        "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
        "findings": [],
        "preserve": [],
        "assumption_check": [],
        "not_reviewed": [],
        "unverified": [],
        "human_required": False,
        "verdict": "PROCEED",
        "summary": "reviewed",
    }


def _draft(decision=None, assumes=("D1",)):
    return PlanDraft(
        plan="P1", plan_id="P1", goal="g",
        done_when=("D1",), framework="F", budget={"rounds": 2},
        tasks=(Task("T1", status="pending", done_when="D1",
                    verify="pytest -q", assumes=tuple(assumes)),),
        decisions=(decision,) if decision is not None else (),
    )


def _prepare(driver, draft):
    return driver.prepare(
        "g",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
        confirm=lambda draft: True,
    )


def test_planner_parses_decisions_and_assumes():
    payload = {
        "plan": "P", "plan_id": "P1", "goal": "g",
        "done_when": ["D1"], "framework": "F",
        "tasks": [{
            "id": "T1", "title": "t", "done_when": "D1",
            "assumes": ["D1"],
        }],
        "decisions": [{
            "id": "D1", "title": "选 A/B", "question": "哪个？",
            "options": [
                {"id": "A", "summary": "A"}, {"id": "B", "summary": "B"},
            ],
            "recommendation": "A", "mode": "batchable",
        }],
    }
    draft = parse_initial_plan(json.dumps(payload))
    assert draft.tasks[0].assumes == ("D1",)
    assert draft.decisions[0].id == "D1"
    with pytest.raises(PlannerOutputError, match="assumes 必须是 D<n>"):
        parse_initial_plan(json.dumps({
            **payload,
            "tasks": [{"id": "T1", "done_when": "D1", "assumes": ["A1"]}],
        }))


def test_prepare_persists_planner_decisions_and_assumes(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        decision_reviewer=lambda package: {"D1": "A"},
    )
    assert _prepare(driver, _draft(_decision())).status == "ready"
    plan = store.load()
    assert plan.tasks[0].assumes == ("D1",)
    assert [record.id for record in driver.decision_queue.records] == ["D1"]
    decisions_data = json.loads(
        (tmp_path / "decisions.json").read_text(encoding="utf-8"))
    assert decisions_data["decisions"][0]["id"] == "D1"
    assert any(event.kind == "decision.proposed"
               for event in store.events())
    record = driver.run_step()
    assert record.status == "ok"
    stored = driver.decision_queue.records[0]
    assert stored.status == "confirmed"
    assert stored.resolution_source == "decision_reviewer"
    assert any(event.kind == "decision.reviewed"
               and event.actor == "decision_reviewer"
               for event in store.events())


def test_decision_reviewer_blocks_irreversible_before_call(tmp_path):
    store = PlanStore(tmp_path)
    called = []
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        decision_reviewer=lambda package: called.append(package) or {"D1": "A"},
    )
    assert _prepare(
        driver,
        _draft(_decision(reversibility="irreversible")),
    ).status == "ready"
    record = driver.run_step()
    assert record.status == "decision_review_needed"
    assert "irreversible" in record.reason
    assert not called
    assert driver.decision_queue.records[0].status == "tentative"


def test_irreversible_decision_runs_irreversible_gate_before_save(tmp_path):
    store = PlanStore(tmp_path)
    manifest = GateManifest(gates=(
        Gate("irreversible-gate",
             (sys.executable, "-c", "import sys; sys.exit(1)"),
             scope=("docs/**",)),
    ))
    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        decision_reviewer=lambda package: {"D1": "A"},
    )
    assert _prepare(
        driver,
        _draft(_decision(reversibility="irreversible")),
    ).status == "ready"
    record = driver.run_step()
    assert record.status == "gate_failed"
    assert record.reason == "irreversible gate failed"
    assert store.load().tasks[0].status != "done"
    events = RuntimeLog(tmp_path).events()
    gates = [
        event for event in events
        if event["event"] == "gate.run"
        and event["source"] == "driver.irreversible"
    ]
    assert gates and gates[0]["data"]["layer"] == "irreversible"


def test_irreversible_decision_gets_o4_review_before_human_stop(tmp_path):
    store = PlanStore(tmp_path)
    requests = []

    def reviewer(request):
        requests.append(request)
        return _review_report(request)

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=reviewer,
    )
    assert _prepare(
        driver,
        _draft(_decision(reversibility="irreversible")),
    ).status == "ready"
    record = driver.run_step()
    assert record.status == "decision_review_needed"
    irreversible_calls = [
        request for request in requests
        if request.layer == "irreversible"
        and request.trigger == "irreversible"
        and request.node_kind == "irreversible_decision"
    ]
    assert len(irreversible_calls) == 1
    assert driver.decision_queue.records[0].status == "tentative"
    events = RuntimeLog(tmp_path).events()
    assert any(
        event["event"] == "review.run"
        and event["source"] == "o4.irreversible"
        for event in events
    )


def test_irreversible_o4_human_required_stops_for_human(tmp_path):
    store = PlanStore(tmp_path)

    def reviewer(request):
        report = _review_report(request)
        if request.layer == "irreversible":
            report["human_required"] = True
        return report

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=reviewer,
    )
    assert _prepare(
        driver,
        _draft(_decision(reversibility="irreversible")),
    ).status == "ready"
    record = driver.run_step()
    assert record.status == "human_review_needed"
    assert record.reason == "irreversible review human_required"
    assert store.load().tasks[0].status != "done"
    assert [item.kind for item in driver.review_queue.open_items()] == [
        "review_blocked"]


def test_executor_produced_decision_enters_driver_queue(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8")
    decision = {
        "id": "D1", "title": "选择实现路径", "question": "走 A 还是 B？",
        "options": [
            {"id": "A", "summary": "路径 A"},
            {"id": "B", "summary": "路径 B"},
        ],
        "recommendation": "A", "mode": "blocking",
    }
    reply = build_response(
        status="ok",
        actions=[
            "- mut: src/a.py#/f",
            "- decision: " + json.dumps(decision, ensure_ascii=False),
        ],
        note="fix",
        code="def f():\n    return 2\n",
    )
    calls = []

    def call(system, user, budget):
        calls.append(user)
        return {"text": reply}

    executor = make_step_executor(
        test_path="tests/test_a.py", call=call,
    )
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor=executor,
    )
    draft = PlanDraft(
        plan="P1", plan_id="P1", goal="g", done_when=("D1",),
        framework="F", budget={"rounds": 2},
        tasks=(Task(
            "T1", title="改 src/a.py 的 f 返回 2",
            verify="pytest tests/test_a.py", done_when="D1",
        ),),
    )
    assert _prepare(driver, draft).status == "ready"
    record = driver.run_step()
    assert record.status == "decision_review_needed"
    assert [item.id for item in driver.decision_queue.records] == ["D1"]
    assert (tmp_path / "src" / "a.py").read_text(
        encoding="utf-8") == "def f():\n    return 2\n"


def test_executor_duplicate_decision_id_same_content_is_idempotent(tmp_path):
    store = PlanStore(tmp_path)
    decision = _decision(mode="batchable", impact="low")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(decision,)),
    )
    assert _prepare(driver, _draft(decision=decision)).status == "ready"
    record = driver.run_step()
    assert record.status == "ok"
    assert [item.id for item in driver.decision_queue.records] == ["D1"]


def test_executor_conflicting_duplicate_decision_is_fail_closed(tmp_path):
    store = PlanStore(tmp_path)
    decision = _decision(mode="batchable", impact="low")
    conflict = _decision(
        title="不同的路径", mode="batchable", impact="low")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(conflict,)),
    )
    assert _prepare(driver, _draft(decision=decision)).status == "ready"
    record = driver.run_step()
    assert record.status == "failed"
    assert "conflict" in record.reason
    assert [item.title for item in driver.decision_queue.records] == [
        decision.title]
    assert store.load().tasks[0].status != "done"


def test_duplicate_decision_with_pending_review_is_serializable(tmp_path):
    store = PlanStore(tmp_path)
    decision = _decision(mode="batchable", impact="low")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",),
            decisions=(decision, decision)),
        reviewer=lambda request: _review_report(request),
    )
    assert _prepare(driver, _draft(decision=decision)).status == "ready"
    record = driver.run_step()
    assert record.status == "ok"
    assert [item.id for item in driver.decision_queue.records] == ["D1"]


def test_planner_duplicate_decision_conflict_is_logged_not_overwritten(
    tmp_path,
):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    original = _decision(mode="batchable", impact="low")
    driver.decision_queue.add(original)
    added = driver._add_planner_decisions(
        (_decision(title="不同标题", mode="batchable", impact="low"),),
        source="test_planner",
    )
    assert added == ()
    assert driver.decision_queue.records[0].title == original.title
    assert any(event.kind == "decision.proposed_conflict"
               for event in store.events())


def test_irreversible_decision_is_critical_without_batch_wait():
    decision = _decision(
        mode="batchable", impact="low", reversibility="irreversible")
    trigger = review_trigger((decision,), batch_size=3)
    assert trigger.kind == "critical"


def test_decision_reviewer_override_triggers_rework(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        decision_reviewer=lambda package: {"D1": "B"},
    )
    assert _prepare(driver, _draft(_decision())).status == "ready"
    record = driver.run_step()
    assert record.status == "rework_required"
    assert store.load().tasks[0].status == "pending"
    assert any(event.kind == "decision.rework"
               for event in store.events())


def test_task_assumes_drives_decision_rework():
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(
            Task("T1", status="done", done_when="D1",
                 evidence=("ev",), assumes=("D1",)),
            Task("T2", status="pending", hard_deps=("T1",),
                 done_when="D1"),
        ),
    )
    decision = _decision(affected=())
    outcome = apply_decision_rework(plan, decision, "B")
    assert set(outcome.affected_tasks) == {"T1", "T2"}
    assert all(task.status == "pending" for task in outcome.plan.tasks)


def test_basis_recompute_observes_code_snapshots(tmp_path):
    (tmp_path / "src").mkdir()
    path = tmp_path / "src" / "a.py"
    path.write_text("x = 1\n", encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store = PlanStore(tmp_path)
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    driver.decision_queue.add(_decision(
        mode="batchable", impact="low",
        confidence_basis=(
            BasisRef("code", "src/a.py",
                     snapshot=f"sha256:{digest}"),),
    ))
    changed = driver.refresh_decision_basis()
    assert changed == (("D1", "intact"),)
    path.write_text("x = 2\n", encoding="utf-8")
    changed = driver.refresh_decision_basis()
    assert changed == (("D1", "weakened"),)
    assert any(event.kind == "decision.basis_recomputed"
               for event in store.events())


def test_basis_recompute_observes_requirement_anchor(tmp_path):
    text = t9_requirements.add_question(
        "# REQUIREMENTS\n", "A1", question="先校验还是先计算？",
        field="accept", options=["先校验", "先计算"], default="先校验",
    )
    text = t9_requirements.set_answer(
        text, "A1", "先校验", "USER")
    req = tmp_path / "REQUIREMENTS.md"
    req.write_text(text, encoding="utf-8")
    section = t9_requirements.section(text, "A1")
    digest = hashlib.sha256(section.encode("utf-8")).hexdigest()
    store = PlanStore(tmp_path)
    store.save(Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    ), actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    driver.decision_queue.add(_decision(
        mode="batchable", impact="low",
        confidence_basis=(
            BasisRef("requirement", "REQUIREMENTS.md#A1",
                     snapshot=f"sha256:{digest}"),),
    ))
    assert driver.refresh_decision_basis() == (("D1", "intact"),)
    req.write_text(
        t9_requirements.set_answer(text, "A1", "先计算", "USER"),
        encoding="utf-8")
    assert driver.refresh_decision_basis() == (("D1", "invalidated"),)
    stale = t9_requirements.set_answer(text, "A1", "先校验", "STALE")
    req.write_text(stale, encoding="utf-8")
    driver.decision_queue.set_basis_status("D1", "unknown")
    assert driver.refresh_decision_basis() == (("D1", "invalidated"),)


def test_basis_recompute_observes_test_result_evidence(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task(
            "T1", status="done", done_when="D1",
            verify="pytest tests/test_a.py",
            evidence=(
                "verify:PASS(1.000)", "tests:tests/test_a.py",
            ),
        ),),
    )
    store = PlanStore(tmp_path)
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    driver.decision_queue.add(_decision(
        mode="batchable", impact="low",
        confidence_basis=(
            BasisRef("test", "pytest tests/test_a.py::test_ok",
                     snapshot="pass"),),
    ))
    assert driver.refresh_decision_basis() == (("D1", "intact"),)
    failed = replace(plan, tasks=(
        replace(plan.tasks[0], evidence=(
            "verify:FAIL(E1)", "tests:tests/test_a.py")),
    ))
    store.save(failed, actor="seed")
    assert driver.refresh_decision_basis() == (("D1", "invalidated"),)


def test_basis_recompute_supports_test_result_lines(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1",),
        tasks=(Task(
            "T1", status="done", done_when="D1",
            evidence=("test-result:PASS tests/test_a.py",),
        ),),
    )
    store = PlanStore(tmp_path)
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    driver.decision_queue.add(_decision(
        mode="batchable", impact="low",
        confidence_basis=(
            BasisRef("test", "tests/test_a.py", snapshot="pass"),),
    ))
    assert driver.refresh_decision_basis() == (("D1", "intact"),)
    changed = replace(plan, tasks=(
        replace(plan.tasks[0], evidence=(
            "test-result:FAIL tests/test_a.py",)),
    ))
    store.save(changed, actor="seed")
    assert driver.refresh_decision_basis() == (("D1", "invalidated"),)
