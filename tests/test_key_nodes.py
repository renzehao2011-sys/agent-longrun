"""PLAN-NODE-1/2: key-node persistence, acceptance mapping and binding."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

import pytest

from gate_adapter import Gate, GateManifest
from plan_state import (
    ApprovalRequired,
    KeyNode,
    Plan,
    PlanStore,
    PlanValidationError,
    Task,
    parse_plan,
    render_plan,
    validate_plan,
)
from planner_adapter import PlannerOutputError, parse_initial_plan
from planning_loop import PlanDraft
from t15_driver import ShortPlan, StepOutcome, T15Driver


@dataclass
class _Clarify:
    ok: bool = True
    ir: dict = field(default_factory=lambda: {"ambiguity": []})
    reason: str = ""
    asked: tuple = ()
    reused: tuple = ()
    assumed: tuple = ()
    missing: tuple = ()


def _plan(**over) -> Plan:
    data = dict(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        budget={"rounds": 3}, now="",
        tasks=(
            Task("T1", title="t1", status="pending",
                 verify="pytest -q", done_when="D1",
                 key_node_id="K1"),
            Task("T2", title="t2", status="pending",
                 verify="pytest -q", done_when="D2",
                 key_node_id="K2"),
        ),
        key_nodes=(
            KeyNode("K1", title="node one", done_when=("D1",),
                    status="active"),
            KeyNode("K2", title="node two", done_when=("D2",)),
        ),
        current_key_node="K1",
    )
    data.update(over)
    return Plan(**data)


def test_key_nodes_roundtrip_and_render(tmp_path):
    store = PlanStore(tmp_path)
    saved = store.save(_plan(), actor="seed")
    text = (tmp_path / "plan.md").read_text(encoding="utf-8")
    assert "key_nodes:" in text and "current_key_node: K1" in text
    assert "## Key Nodes" in text and "node two" in text
    assert "key_node_id" in text
    loaded = store.load()
    assert loaded == saved
    assert loaded.key_nodes[0].done_when == ("D1",)
    assert loaded.tasks[1].key_node_id == "K2"


def test_key_node_validation_rejects_bad_mapping():
    validate_plan(_plan())
    cases = [
        ({"key_nodes": (KeyNode("K1", title="x", status="active"),)},
         "至少需要一条"),
        ({"key_nodes": (KeyNode("K1", title="x", done_when=("D9",),
                                status="active"),)},
         "不在 plan.done_when"),
        ({"key_nodes": (KeyNode("K1", title="x", done_when=("D1",),
                                status="active"),)},
         "没有覆盖"),
        ({"current_key_node": "K9"}, "current_key_node"),
        ({"current_key_node": ""}, "current_key_node"),
        ({"tasks": (Task("T1", done_when="D1"),)}, "key_node_id"),
        ({"tasks": (Task("T1", done_when="D1", key_node_id="K2"),)},
         "不属于关键节点"),
        ({"key_nodes": (), "current_key_node": "K1"}, "key_nodes"),
    ]
    for overrides, match in cases:
        with pytest.raises(PlanValidationError, match=match):
            validate_plan(_plan(**overrides))


def test_key_nodes_are_protected_by_plan_approval(tmp_path):
    store = PlanStore(tmp_path)
    store.save(_plan(), actor="seed")
    changed = _plan(key_nodes=(
        KeyNode("K1", title="renamed", done_when=("D1",),
                status="active"),
        KeyNode("K2", title="node two", done_when=("D2",)),
    ))
    with pytest.raises(ApprovalRequired, match="key_nodes"):
        store.save(changed, actor="planner")
    saved = store.save(changed, actor="t22_fullauto", approval="auto-review")
    assert saved.key_nodes[0].title == "renamed"


def _structured_payload():
    return {
        "plan_id": "P1", "goal": "g",
        "done_when": ["D1", "D2"], "budget": {"rounds": 2},
        "tasks": [
            {"id": "T1", "title": "t1", "done_when": "D1",
             "key_node_id": "K1"},
            {"id": "T2", "title": "t2", "done_when": "D2",
             "key_node_id": "K2"},
        ],
        "key_nodes": [
            {"id": "K1", "title": "node one", "status": "active",
             "done_when": ["D1"]},
            {"id": "K2", "title": "node two", "status": "pending",
             "done_when": ["D2"]},
        ],
        "current_key_node": "K1",
    }


def test_initial_planner_parses_structured_key_nodes():
    draft = parse_initial_plan(json.dumps(_structured_payload()))
    assert draft.key_nodes == ("node one", "node two")
    assert [node.id for node in draft.key_node_specs] == ["K1", "K2"]
    assert draft.current_key_node == "K1"
    assert draft.tasks[0].key_node_id == "K1"
    assert draft.key_node_specs[1].done_when == ("D2",)


def test_initial_planner_rejects_incomplete_key_node_mapping():
    raw = _structured_payload()
    raw["tasks"][0].pop("key_node_id")
    with pytest.raises(PlannerOutputError, match="key_node_id"):
        parse_initial_plan(json.dumps(raw))
    raw = _structured_payload()
    raw["key_nodes"] = [raw["key_nodes"][0]]
    with pytest.raises(PlannerOutputError, match="没有覆盖"):
        parse_initial_plan(json.dumps(raw))
    raw = _structured_payload()
    raw["current_key_node"] = "K9"
    with pytest.raises(PlannerOutputError, match="current_key_node"):
        parse_initial_plan(json.dumps(raw))


def test_legacy_string_key_nodes_remain_display_only(tmp_path):
    raw = _structured_payload()
    raw["key_nodes"] = ["M1"]
    raw["current_key_node"] = ""
    for task in raw["tasks"]:
        task.pop("key_node_id", None)
    draft = parse_initial_plan(json.dumps(raw))
    assert draft.key_nodes == ("M1",)
    assert draft.key_node_specs == ()
    assert draft.current_key_node == ""


def test_driver_prepare_persists_key_nodes_and_cli_confirmation(tmp_path):
    draft = PlanDraft(
        plan="P", plan_id="P1", goal="g",
        done_when=("D1", "D2"), framework="F", budget={"rounds": 2},
        big_step="free text should be replaced",
        key_nodes=("node one", "node two"),
        key_node_specs=(
            KeyNode("K1", title="node one", done_when=("D1",),
                    status="active"),
            KeyNode("K2", title="node two", done_when=("D2",)),
        ),
        current_key_node="K1",
        tasks=(Task("T1", title="t1", status="pending",
                    verify="pytest -q", done_when="D1",
                    key_node_id="K1"),),
    )
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    prepared = driver.prepare(
        "task",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: _Clarify(),
        planner=lambda *args, **kwargs: draft,
        confirm=lambda draft: True,
    )
    assert prepared.status == "ready"
    plan = store.load()
    assert [node.id for node in plan.key_nodes] == ["K1", "K2"]
    assert plan.current_key_node == "K1"
    assert plan.tasks[0].key_node_id == "K1"
    assert plan.big_step == "K1: node one"
    assert "## Key Nodes" in (tmp_path / "plan.md").read_text(
        encoding="utf-8")
    from t22_fullauto import MarkdownHandoffBuilder
    document = MarkdownHandoffBuilder(tmp_path).build(
        driver, cycle_id="C1", status="needs_clarification",
        reason="test", plan=plan, record=None)
    assert "关键节点" in document.content
    assert "K2" in document.content


def test_replan_binds_short_plan_tasks_to_current_key_node(tmp_path):
    store = PlanStore(tmp_path)
    plan = _plan(tasks=(
        Task("T1", title="t1", status="done", verify="pytest -q",
             done_when="D1", evidence=("ev",), key_node_id="K1"),
    ), key_nodes=(
        KeyNode("K1", title="node one", done_when=("D1", "D2"),
                status="active"),
    ), current_key_node="K1")
    # Keep coverage complete with one node holding both criteria.
    plan = Plan(
        plan_id=plan.plan_id, goal=plan.goal, done_when=("D1", "D2"),
        budget={"rounds": 3}, tasks=plan.tasks,
        key_nodes=plan.key_nodes, current_key_node="K1",
    )
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(
            tasks=(Task("T2", title="t2", status="pending",
                        verify="pytest -q", done_when="D2"),),
            big_step="S2", now="T2",
        ),
    )
    outcome = driver.replan(reason="window_exhausted")
    assert outcome.status == "ready"
    saved = store.load()
    t2 = next(task for task in saved.tasks if task.id == "T2")
    assert t2.key_node_id == "K1"
    assert saved.current_key_node == "K1"
    assert saved.key_nodes == plan.key_nodes


def test_replan_refuses_unfinished_tasks(tmp_path):
    store = PlanStore(tmp_path)
    store.save(_plan(done_when=("D1",), tasks=(
        Task("T1", title="t1", status="pending", verify="pytest -q",
             done_when="D1", key_node_id="K1"),
    ), key_nodes=(
        KeyNode("K1", title="node one", done_when=("D1",),
                status="active"),
    ), current_key_node="K1"), actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(tasks=(
            Task("T2", title="t2", status="pending", done_when="D1",
                 verify="pytest -q"),
        )),
    )
    with pytest.raises(Exception, match="replan 只允许"):
        driver.replan(reason="test")


def test_replan_rejects_future_key_node_and_uncovered_criteria(tmp_path):
    # Short planner may only plan the current key node.
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",), key_node_id="K1"),),
        key_nodes=(
            KeyNode("K1", title="node one", done_when=("D1",),
                    status="active"),
            KeyNode("K2", title="node two", done_when=("D2",)),
        ),
        current_key_node="K1",
    )
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(
            key_node_id="K2",
            tasks=(Task("T2", status="pending", done_when="D2",
                        verify="pytest -q", key_node_id="K2"),),
        ),
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "needs_clarification"
    assert "不一致" in outcome.reason

    # The next mid-plan must cover all still-uncovered current node criteria.
    other = tmp_path / "uncovered"
    store2 = PlanStore(other)
    plan2 = Plan(
        plan_id="P2", goal="g", done_when=("D1", "D2"),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",), key_node_id="K1"),),
        key_nodes=(
            KeyNode("K1", title="node one", done_when=("D1", "D2"),
                    status="active"),
        ),
        current_key_node="K1",
    )
    saved2 = store2.save(plan2, actor="seed")
    driver2 = T15Driver(
        other, store2, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(
            tasks=(Task("T2", status="pending", done_when="D1",
                        verify="pytest -q"),),
        ),
    )
    outcome2 = driver2.replan(reason="test")
    assert outcome2.status == "needs_clarification"
    assert "未覆盖" in outcome2.reason
    assert store2.load() == saved2


def test_short_planner_parses_key_node_id():
    from planner_adapter import parse_short_plan
    short = parse_short_plan(json.dumps({
        "tasks": [], "key_node_id": "K2", "gaps": [],
    }))
    assert short.key_node_id == "K2"


def _review_report(request):
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": request.review_id,
        "reviewer": {"model": "stub-reviewer", "session": "s1",
                     "readonly": True},
        "node": {
            "id": request.node_id, "kind": request.node_kind,
            "plan_revision": request.plan_revision,
        },
        "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
        "artifacts": [
            {"path": "src/a.py", "content_hash": "sha256:x"}],
        "findings": [],
        "preserve": [],
        "assumption_check": [],
        "not_reviewed": [],
        "unverified": [],
        "human_required": False,
        "verdict": "PROCEED",
        "summary": "key node ok",
    }


def test_key_node_mode_runs_full_gate_and_o4_then_advances(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        budget={"rounds": 4},
        tasks=(
            Task("T1", title="t1", status="pending", verify="pytest -q",
                 done_when="D1", key_node_id="K1"),
            Task("T2", title="t2", status="pending", verify="pytest -q",
                 done_when="D2", key_node_id="K2"),
        ),
        key_nodes=(
            KeyNode("K1", title="node one", done_when=("D1",),
                    status="active"),
            KeyNode("K2", title="node two", done_when=("D2",)),
        ),
        current_key_node="K1",
    )
    store.save(plan, actor="seed")
    manifest = GateManifest(gates=(
        Gate("light", (sys.executable, "-c", "print('light')"),
             scope=("src/**",), step=True),
        Gate("full", (sys.executable, "-c", "print('full')"),
             scope=("**",), step=False),
    ))
    requests = []

    def reviewer(request):
        requests.append(request)
        return _review_report(request)

    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(
            ok=True, evidence=("ev",),
            changed_paths=("src/a.py",),
        ),
        reviewer=reviewer,
    )
    result = driver.run(max_steps=2)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == ["ok", "ok"]
    assert [
        (request.node_id, request.node_kind, request.layer,
         request.trigger)
        for request in requests
    ] == [
        ("K1", "key_node", "milestone", "key_node_done"),
        ("K2", "key_node", "milestone", "key_node_done"),
    ]
    final = store.load()
    assert [node.status for node in final.key_nodes] == ["done", "done"]
    assert final.current_key_node == ""
    assert driver.is_plan_complete(final)
    updates = [
        event for event in store.events()
        if event.kind == "plan.updated"
        and "key_nodes" in (event.data.get("changed") or ())
    ]
    assert updates and all(
        str(event.data.get("approval") or "").startswith("o4-review:")
        for event in updates
    )
    assert any(event.kind == "key_node.done" for event in store.events())
    log = (tmp_path / "run.log.md").read_text(encoding="utf-8")
    assert "关键节点 K1 已完成" in log
    from runtime_log import RuntimeLog
    events = RuntimeLog(tmp_path).events()
    step_gates = [
        event for event in events
        if event["event"] == "gate.run"
        and event["source"] == "driver.step"
    ]
    key_gates = [
        event for event in events
        if event["event"] == "gate.run"
        and event["source"] == "driver.key_node"
    ]
    assert step_gates and all(
        [item["name"] for item in event["data"]["results"]] == ["light"]
        for event in step_gates
    )
    assert len(key_gates) == 2 and all(
        [item["name"] for item in event["data"]["results"]]
        == ["light", "full"]
        for event in key_gates
    )
    review_events = [
        event for event in events
        if event["event"] == "review.run"
    ]
    assert len(review_events) == 2
    assert all(event["data"]["verdict"] == "PROCEED"
               for event in review_events)


def test_key_node_mid_planning_advances_to_next_key_node(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"),
        tasks=(Task("T1", title="t1", status="pending",
                    verify="pytest -q", done_when="D1",
                    key_node_id="K1"),),
        key_nodes=(
            KeyNode("K1", title="node one", done_when=("D1",),
                    status="active"),
            KeyNode("K2", title="node two", done_when=("D2",)),
        ),
        current_key_node="K1",
    )
    store.save(plan, actor="seed")
    manifest = GateManifest(gates=(
        Gate("light", (sys.executable, "-c", "print('light')"),
             scope=("src/**",), step=True),
        Gate("full", (sys.executable, "-c", "print('full')"),
             scope=("**",), step=False),
    ))
    requests = []
    short_requests = []

    def reviewer(request):
        requests.append(request)
        return _review_report(request)

    def short(request):
        short_requests.append(request)
        if len(short_requests) > 1:
            return ShortPlan()
        return ShortPlan(
            key_node_id="K2",
            tasks=(Task("T2", title="t2", status="pending",
                        verify="pytest -q", done_when="D2",
                        key_node_id="K2"),),
            big_step="free text should not win",
            now="T2",
        )

    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        reviewer=reviewer, short_planner=short,
    )
    result = driver.run(max_steps=3)
    assert result.status == "completed"
    final = store.load()
    assert final.big_step == ""
    assert final.current_key_node == ""
    assert [task.id for task in final.tasks] == ["T1", "T2"]
    assert [task.key_node_id for task in final.tasks] == ["K1", "K2"]
    assert len(short_requests) == 2
    assert short_requests[0].plan.current_key_node == "K2"
    assert short_requests[0].plan.big_step == "K2: node two"
    assert short_requests[1].plan.current_key_node == ""
    assert [request.node_id for request in requests] == ["K1", "K2"]
