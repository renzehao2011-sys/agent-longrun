"""T22 minimal controlled full-auto: opt-in stop recovery with audit trail."""
from __future__ import annotations

import json

import pytest

import t15_cli
from ambiguity import StructuredGap
from cost_ledger import CostContext, CostLedger
from decision_gate import DecisionRecord, Option, ReworkEstimate
from gate_adapter import GateManifest
from goal_drift import DriftPolicy, GoalDriftMonitor
from hitl import HitlGate, OperationRequest
from plan_state import Plan, PlanStore, Task
from runtime_log import RuntimeLog
from t15_driver import StepOutcome, StepRecord, T15Driver
from t15_runtime import build_t15_runtime
from t22_fullauto import (
    ACTION_BY_STOP,
    DECISION_PROTOCOL,
    FullAutoConfig,
    MarkdownHandoffBuilder,
    T22FullAuto,
    AutoDecisionError,
    normalize_review_result,
    validate_auto_decision,
)
from t22_reviewer import (
    AutoReviewError,
    make_independent_auto_reviewer,
    make_no_tool_auto_reviewer,
)


REVIEWER = {
    "model": "stub-reviewer", "session": "independent-process:4242",
    "readonly": True, "tools": False, "independent": True,
}


def _seed(root, *, tasks=None, done_when=("D1",), goal="finish task",
          constraints=()):
    store = PlanStore(root)
    plan = Plan(
        plan_id="P1", goal=goal, done_when=tuple(done_when),
        constraints=tuple(constraints), budget={"rounds": 20},
        tasks=tuple(tasks or (
            Task("T1", title="task one", status="pending",
                 verify="pytest tests/test_a.py", done_when=done_when[0]),
        )),
    )
    saved = store.save(plan, actor="seed")
    GoalDriftMonitor(root, store=store).initialize(saved, overwrite=True)
    return store, saved


def _requirements(root, *, answer="", source="open"):
    (root / "REQUIREMENTS.md").write_text(
        "# REQUIREMENTS\n\n"
        "## A1\n"
        "- 字段：api\n"
        "- 问题：Which API?\n"
        "- 选项：REST | gRPC | 都不对，我直接说\n"
        "- 默认：REST\n"
        "- 影响：impl\n"
        f"- 回答：{answer}\n"
        f"- 来源：{source}\n",
        encoding="utf-8",
    )


def _ok_executor(request):
    return StepOutcome(ok=True, evidence=("verify:PASS(1.000)",))


def _driver(root, store, *, full_auto=None, executor=_ok_executor,
            drift_policy=None, short_planner=None,
            decision_step_limit=None, runtime_log=None):
    return T15Driver(
        root, store, GateManifest(gates=()), executor,
        full_auto=full_auto, drift_policy=drift_policy,
        short_planner=short_planner,
        decision_step_limit=decision_step_limit,
        runtime_log=runtime_log,
    )


def _decision_record(decision_id="D1", **overrides):
    data = {
        "id": decision_id, "title": "入口方案",
        "question": "选 A 还是 B？",
        "options": (Option("A", "A 路径"), Option("B", "B 路径")),
        "recommendation": "A", "impact": "high",
        "reversibility": "local", "mode": "blocking",
        "affected": ("T1",),
    }
    data.update(overrides)
    return DecisionRecord(**data)


def _decision(request, action, *, verdict="apply", reason="reviewed",
              **overrides):
    data = {
        "protocol": DECISION_PROTOCOL,
        "cycle_id": request["cycle_id"],
        "stop_state": request["stop_state"],
        "verdict": verdict,
        "action": action,
        "reason": reason,
        "verification": {
            "commands": ["pytest -q"],
            "expected": "tests pass",
        },
        "risks": [],
        "unknowns": [],
        "confidence": "medium",
    }
    data.update(overrides)
    return data


def _wrap(request, action, *, verdict="apply", usage=None, reviewer=None,
          **overrides):
    return {
        "decision": _decision(
            request, action, verdict=verdict, **overrides),
        "reviewer": dict(reviewer or REVIEWER),
        "usage": dict(usage or {"tokens_in": 5, "tokens_out": 3,
                                "calls": 1}),
    }


class FakeReviewer:
    def __init__(self, factory):
        self.factory = factory
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        if callable(self.factory):
            return self.factory(request, len(self.requests))
        return self.factory


def _controller(root, store, reviewer, **config):
    defaults = {"enabled": True}
    defaults.update(config)
    runtime_log = defaults.pop("runtime_log", None)
    return T22FullAuto(
        root, store, config=FullAutoConfig(**defaults), reviewer=reviewer,
        run_id="test-run", runtime_log=runtime_log,
    )


def test_default_off_is_noop_and_runtime_has_no_controller(tmp_path):
    assert FullAutoConfig().enabled is False
    store, _saved = _seed(tmp_path)
    controller = T22FullAuto(tmp_path, store, config=FullAutoConfig())
    assert not controller.handles("needs_clarification")
    assert not controller.handles("revise_required")
    driver = _driver(tmp_path, store, full_auto=controller)
    assert driver.run(max_steps=1).status == "completed"
    assert not (tmp_path / "t22_auto").exists()

    other = tmp_path / "runtime"
    other.mkdir()
    runtime = build_t15_runtime(
        other, manifest=GateManifest(gates=()),
        call=lambda system, user, budget: {"text": "{}"})
    assert runtime.driver.full_auto is None


def test_recovery_only_runs_in_driver_run_loop(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(
        lambda request, _n: pytest.fail("reviewer must not run in run_step"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    record = driver.run_step()
    assert record.status == "needs_clarification"
    assert reviewer.requests == []
    assert not (tmp_path / "t22_auto").exists()


def test_handoff_has_required_sections_candidates_and_redaction(tmp_path):
    store, saved = _seed(
        tmp_path, goal="finish sk-SECRET1234567890",
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py", done_when="D1"),))
    driver = _driver(tmp_path, store)
    builder = MarkdownHandoffBuilder(tmp_path)
    document = builder.build(
        driver, cycle_id="T22-test", status="needs_clarification",
        reason="api_key=RAWSECRET123", plan=saved, record=None)
    path = document.write()
    assert path.is_file() and "handoff" in path.parts
    content = path.read_text(encoding="utf-8")
    for section in (
        "## 1. 现状", "## 2. 原 plan 与快照",
        "## 3. 当前修改产物与证据", "## 4. 出现的问题与原因",
        "## 5. 决策点与候选选项", "## 6. 约束与验收标准",
        "## 7. 给独立审查者的输出要求",
    ):
        assert section in content
    assert str((tmp_path / "plan.md").resolve()) in content
    assert "停止类型：" in content
    assert "选项 A" in content and "选项 B" in content and "选项 C" in content
    assert "不是强制菜单" in content
    assert "sk-SECRET1234567890" not in content
    assert "RAWSECRET123" not in content
    assert "[REDACTED]" in content
    assert document.redactions >= 2


def test_handoff_includes_structured_ambiguity_views(tmp_path):
    store, saved = _seed(
        tmp_path, goal="finish",
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py", done_when="D1"),))
    driver = _driver(tmp_path, store)
    driver.decision_queue.add(_decision_record())
    document = MarkdownHandoffBuilder(tmp_path).build(
        driver, cycle_id="T22-amb", status="decision_review_needed",
        reason="decision review", plan=saved, record=None)
    content = document.content
    assert "歧义路由" in content
    assert "route=review" in content
    assert "ambiguity-subagent-v1" in content


def test_handoff_shows_structured_gap_details(tmp_path):
    store, saved = _seed(
        tmp_path, goal="finish",
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py", done_when="D1"),))
    driver = _driver(tmp_path, store)
    record = StepRecord(
        "needs_clarification", saved, reason="missing answer",
        gap_details=(StructuredGap(
            text="API 版本未确认",
            category="acceptance",
            key_node_ref="K1",
            acceptance="D1",
            task_id="T1",
        ),),
    )
    document = MarkdownHandoffBuilder(tmp_path).build(
        driver, cycle_id="T22-gap", status="needs_clarification",
        reason="missing answer", plan=saved, record=record)
    assert "结构化缺口" in document.content
    assert "API 版本未确认" in document.content
    assert "key_node_ref=K1" in document.content


def test_boundary_gap_blocks_auto_assume_decision():
    request = {"cycle_id": "C1", "stop_state": "needs_clarification"}
    raw = _decision(request, {
        "kind": "assume_requirements",
        "answers": {"A1": "REST"},
    })
    with pytest.raises(AutoDecisionError, match="不能自动处理"):
        validate_auto_decision(
            raw, cycle_id="C1", stop_state="needs_clarification",
            gap_details=(StructuredGap(
                text="跨边界操作需要人工授权",
                category="boundary", key_node_ref="K1",
            ),),
        )
    for category in (
            "state", "state_observation", "state_recovery",
            "goal", "priority"):
        with pytest.raises(AutoDecisionError, match="不能自动处理"):
            validate_auto_decision(
                raw, cycle_id="C1", stop_state="needs_clarification",
                gap_details=(StructuredGap(
                    text=f"{category} 缺口需要人工判断",
                    category=category,
                ),),
            )
    allowed = validate_auto_decision(
        raw, cycle_id="C1", stop_state="needs_clarification",
        gap_details=(StructuredGap(
            text="API 版本未确认", category="requirement",
            key_node_ref="K1", acceptance="D1",
        ),),
    )
    assert allowed.action == "assume_requirements"


def test_independent_auto_reviewer_runs_in_child_and_attests_no_tools(tmp_path):
    seen = []

    def call(system, user, budget):
        seen.append((system, user))
        request = json.loads(user)
        decision = _decision(
            request, {"kind": "stop"}, verdict="stop",
            reason="insufficient evidence")
        return {
            "text": json.dumps(decision, ensure_ascii=False),
            "tokens_in": 11, "tokens_out": 7,
        }

    reviewer = make_independent_auto_reviewer(
        call=call, model="stub-independent", timeout_s=30)
    request = {
        "protocol": "t22-auto-review-request-v1",
        "cycle_id": "C1", "stop_state": "needs_clarification",
        "plan_revision": 1, "handoff_path": "/tmp/handoff.md",
        "handoff": "# handoff", "allowed_actions": [
            "assume_requirements", "plan_update", "stop"],
        "previous_feedback": [], "previous_attempts": [],
    }
    result = reviewer(request)
    assert result["decision"]["cycle_id"] == "C1"
    assert result["decision"]["verdict"] == "stop"
    assert result["reviewer"]["model"] == "stub-independent"
    assert result["reviewer"]["session"].startswith("independent-process:")
    assert result["reviewer"]["readonly"] is True
    assert result["reviewer"]["tools"] is False
    assert result["reviewer"]["independent"] is True
    assert result["usage"] == {"tokens_in": 11, "tokens_out": 7, "calls": 1}
    assert seen and "无工具" in seen[0][0]


def test_independent_auto_reviewer_fails_closed_on_bad_json(tmp_path):
    reviewer = make_independent_auto_reviewer(
        call=lambda system, user, budget: {"text": "not-json"},
        timeout_s=30)
    request = {
        "protocol": "t22-auto-review-request-v1",
        "cycle_id": "C1", "stop_state": "needs_clarification",
        "handoff": "# handoff",
    }
    with pytest.raises(AutoReviewError):
        reviewer(request)


def test_independent_auto_reviewer_records_cost_ledger(tmp_path):
    ledger = CostLedger(tmp_path, run_id="cost-run")
    context = CostContext(phase="t22_auto")

    def call(system, user, budget):
        request = json.loads(user)
        decision = _decision(
            request, {"kind": "stop"}, verdict="stop", reason="stop")
        return {
            "text": json.dumps(decision, ensure_ascii=False),
            "tokens_in": 11, "tokens_out": 7,
        }

    reviewer = make_independent_auto_reviewer(
        call=call, model="stub-cost", timeout_s=30,
        ledger=ledger, context=context)
    reviewer({
        "protocol": "t22-auto-review-request-v1", "cycle_id": "C1",
        "stop_state": "needs_clarification", "handoff": "# handoff",
    })
    entries = ledger.entries("cost-run")
    assert len(entries) == 1
    assert entries[0]["component"] == "t22_reviewer"
    assert entries[0]["model"] == "stub-cost"
    assert entries[0]["tokens_in"] == 11
    assert entries[0]["tokens_out"] == 7
    assert entries[0]["phase"] == "t22_auto"
    assert entries[0]["ok"] is True


def test_in_process_reviewer_is_not_attested_independent():
    def call(system, user, budget):
        request = json.loads(user)
        decision = _decision(request, {"kind": "stop"}, verdict="stop",
                             reason="stop")
        return {"text": json.dumps(decision), "tokens_in": 3,
                "tokens_out": 2}

    reviewer = make_no_tool_auto_reviewer(call=call, model="stub")
    result = reviewer({
        "protocol": "t22-auto-review-request-v1", "cycle_id": "C1",
        "stop_state": "needs_clarification", "handoff": "# handoff",
    })
    assert result["reviewer"]["independent"] is False
    assert result["reviewer"]["tools"] is False
    assert result["usage"]["tokens_in"] == 3


def test_needs_clarification_auto_assume_answers_and_continues(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "assume_requirements",
                  "answers": {"A1": "REST"}}))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == [
        "needs_clarification", "ok"]
    assert len(reviewer.requests) == 1
    request = reviewer.requests[0]
    assert request["stop_state"] == "needs_clarification"
    assert request["handoff_path"].endswith(".md")
    text = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "回答：REST" in text and "来源：ASSUME" in text
    ask = (tmp_path / "ASK_QUEUE.md").read_text(encoding="utf-8")
    assert "## A1" in ask and "自动审查" in ask
    from workflow import store as workflow_store
    conn = workflow_store.connect(tmp_path / "app.db")
    assert conn.execute(
        "SELECT COUNT(*) c FROM claims WHERE kind='answer'").fetchone()["c"] == 1
    events = store.events()
    assert any(e.kind == "fullauto.auto_decision"
               and e.actor == "t22_fullauto" for e in events)
    journal = (tmp_path / "t22_auto" / "journal.jsonl").read_text(
        encoding="utf-8")
    assert "decision.applied" in journal and "review.request" in journal
    reviews = list((tmp_path / "t22_auto" / "reviews").glob("*.json"))
    assert reviews and "applied" in reviews[0].read_text(encoding="utf-8")
    state = json.loads(
        (tmp_path / "t22_auto" / "state.json").read_text(encoding="utf-8"))
    assert state["cycles"] == 1
    assert state["review_tokens"] == 8


def test_needs_clarification_can_define_new_requirement_anchor(tmp_path):
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {
            "kind": "assume_requirements",
            "answers": {"A1": "gRPC"},
            "new_questions": [{
                "id": "A1", "field": "api",
                "question": "Which API should be used?",
                "options": ["REST", "gRPC"], "default": "REST",
                "impact": "wire format",
            }],
        },
        reason="define the missing requirement anchor and assume gRPC"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    text = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "## A1" in text and "回答：gRPC" in text
    assert "来源：ASSUME" in text


def test_revise_required_records_auto_approval_and_continues(tmp_path):
    store, _saved = _seed(tmp_path)
    state_path = tmp_path / "drift.state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["approved_done_when"] = ["D0"]
    state_path.write_text(json.dumps(state), encoding="utf-8")
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "revise", "done_when": ["D1", "D2"]},
        reason="approve current criterion plus follow-up"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(
        tmp_path, store, full_auto=controller,
        drift_policy=DriftPolicy(unmapped_limit=1))
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == [
        "revise_required", "ok"]
    plan = store.load()
    assert plan.goal == "finish task"
    assert plan.done_when == ("D1", "D2")
    updated = [event for event in store.events()
               if event.kind == "plan.updated"
               and "done_when" in (event.data.get("changed") or ())]
    assert updated and updated[-1].actor == "t22_fullauto"
    assert str(updated[-1].data.get("approval") or "").startswith(
        "t22-fullauto:")
    drift = GoalDriftMonitor(tmp_path, store=store).load_state()
    assert drift is not None
    assert drift.revise_history[-1]["source"] == "t22_fullauto"
    assert drift.status == "active"
    assert any(e.kind == "fullauto.auto_decision" for e in store.events())


def test_human_reproject_required_auto_reproject_and_continues(tmp_path):
    store, _saved = _seed(tmp_path)
    driver = _driver(tmp_path, store)
    driver.drift.initialize(store.load(), overwrite=True)
    driver.submit_revise("调整一", done_when=("D1", "D2", "D3"),
                         approval="human-a")
    driver.submit_revise("调整二", done_when=("D1", "D2", "D3", "D4"),
                         approval="human-b")
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "reproject"},
        reason="accept current plan as new baseline after review"))
    controller = _controller(tmp_path, store, reviewer)
    driver.full_auto = controller
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == [
        "human_reproject_required", "ok"]
    events = [event for event in store.events()
              if event.kind == "drift.reproject"]
    assert events and events[-1].actor == "t22_fullauto"
    assert str(events[-1].data.get("approval") or "").startswith(
        "t22-fullauto:")
    drift = GoalDriftMonitor(tmp_path, store=store).load_state()
    assert drift is not None and drift.status == "active"


def test_plan_update_removes_missing_ref_adds_task_and_continues(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {
            "kind": "plan_update",
            "updates": [{"id": "T1", "requirement_refs": [],
                         "title": "wire api with explicit assumption"}],
            "add_tasks": [{
                "id": "T2", "title": "follow-up", "done_when": "D1",
                "verify": "pytest tests/test_a.py",
            }],
        },
        reason="execute T1 with a scoped task and add follow-up"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=2)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == [
        "needs_clarification", "ok", "ok"]
    plan = store.load()
    assert [task.id for task in plan.tasks] == ["T1", "T2"]
    assert plan.tasks[0].requirement_refs == ()
    assert plan.tasks[1].status == "done"
    updated = [event for event in store.events()
               if event.kind == "plan.updated"]
    assert any(event.actor == "t22_fullauto" for event in updated)


def test_invalid_decision_gets_feedback_and_retries(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))

    def factory(request, index):
        if index == 1:
            return _wrap(request, {"kind": "reproject"})
        return _wrap(request, {"kind": "assume_requirements",
                               "answers": {"A1": "gRPC"}})

    reviewer = FakeReviewer(factory)
    controller = _controller(
        tmp_path, store, reviewer, max_review_rounds=2)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    assert len(reviewer.requests) == 2
    assert reviewer.requests[0]["previous_feedback"] == []
    assert reviewer.requests[1]["previous_feedback"]
    assert "action.kind" in reviewer.requests[1]["previous_feedback"][0]
    reviews = sorted((tmp_path / "t22_auto" / "reviews").glob("*.json"))
    assert len(reviews) == 2
    assert '"ok": false' in reviews[0].read_text(encoding="utf-8")
    assert '"ok": true' in reviews[1].read_text(encoding="utf-8")
    text = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "回答：gRPC" in text


def test_rejected_decisions_exhaust_rounds_and_stop(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "plan_update",
                  "updates": [{"id": "T1", "status": "done"}]}))
    controller = _controller(
        tmp_path, store, reviewer, max_review_rounds=2)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=2)
    assert result.status == "needs_clarification"
    assert len(reviewer.requests) == 2
    assert "回答：" not in (tmp_path / "REQUIREMENTS.md").read_text(
        encoding="utf-8").replace("- 回答：\n", "")
    journal = (tmp_path / "t22_auto" / "journal.jsonl").read_text(
        encoding="utf-8")
    assert "review_rejected" in journal
    events = store.events()
    assert any(e.kind == "fullauto.auto_stop"
               and e.data.get("reason_kind") == "review_rejected"
               for e in events)


def test_reviewer_stop_verdict_is_honest_stop(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "stop"}, verdict="stop",
        reason="missing product intent; ask a human"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "needs_clarification"
    text = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "回答：\n" in text and "来源：open" in text
    assert not (tmp_path / "ASK_QUEUE.md").exists()
    events = store.events()
    assert any(e.kind == "fullauto.auto_stop"
               and "missing product intent" in str(e.data.get("reason"))
               for e in events)
    journal = (tmp_path / "t22_auto" / "journal.jsonl").read_text(
        encoding="utf-8")
    assert '"verdict": "stop"' in journal


def test_reviewer_token_budget_stops_before_apply(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "assume_requirements",
                  "answers": {"A1": "REST"}},
        usage={"tokens_in": 10, "tokens_out": 0, "calls": 1}))
    controller = _controller(
        tmp_path, store, reviewer, max_reviewer_tokens=5)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "needs_clarification"
    assert len(reviewer.requests) == 1
    text = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "回答：\n" in text and "回答：REST" not in text
    events = store.events()
    assert any(e.kind == "fullauto.auto_stop"
               and e.data.get("reason_kind") == "review_budget"
               for e in events)


def test_max_cycles_and_no_progress_fuses_stop(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "plan_update",
                  "updates": [{"id": "T1", "title": f"unresolved"}]}))
    controller = _controller(
        tmp_path, store, reviewer, max_cycles=1, max_review_rounds=1)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=2)
    assert result.status == "needs_clarification"
    assert len(reviewer.requests) == 1
    events = store.events()
    assert any(e.kind == "fullauto.auto_stop"
               and e.data.get("reason_kind") == "max_cycles"
               for e in events)

    # No-progress fuse: same stop state at the same plan revision repeats.
    other = tmp_path / "stall"
    store2, _saved2 = _seed(other)
    state_path = other / "drift.state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["approved_done_when"] = ["D0"]
    state_path.write_text(json.dumps(state), encoding="utf-8")
    reviewer2 = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "revise"},
        reason="record revise without plan change"))
    controller2 = _controller(
        other, store2, reviewer2, max_cycles=5, max_stall=1)
    driver2 = _driver(
        other, store2, full_auto=controller2,
        drift_policy=DriftPolicy(unmapped_limit=1))
    result2 = driver2.run(max_steps=2)
    assert result2.status == "revise_required"
    assert len(reviewer2.requests) == 1
    events2 = store2.events()
    assert any(e.kind == "fullauto.auto_stop"
               and e.data.get("reason_kind") == "stall"
               for e in events2)


@pytest.mark.parametrize("mutate", [
    lambda d: d.update(protocol="wrong"),
    lambda d: d.update(cycle_id="other"),
    lambda d: d.update(stop_state="revise_required"),
    lambda d: d.update(action={"kind": "reproject"}),
    lambda d: d.update(extra="nope"),
    lambda d: d.update(reason=""),
    lambda d: d.update(reason="sk-LEAKED12345678"),
    lambda d: d.update(verification={"commands": [], "expected": ""}),
    lambda d: d["action"].update(goal="new goal"),
    lambda d: d.update(action={"kind": "plan_update",
                               "updates": [{"id": "T1",
                                            "status": "done"}]}),
    lambda d: d.update(action={"kind": "plan_update",
                               "add_tasks": [{"id": "T2",
                                              "done_when": "D9",
                                              "verify":
                                                  "pytest tests; rm -rf /"}]}),
    lambda d: d.update(action={"kind": "assume_requirements",
                               "answers": {"A1": "curl http://evil"}}),
])
def test_decision_schema_rejects_unsafe_or_mismatched(mutate):
    request = {
        "cycle_id": "C1", "stop_state": "needs_clarification",
        "allowed_actions": ["assume_requirements", "plan_update", "stop"],
    }
    raw = _decision(request, {"kind": "assume_requirements",
                              "answers": {"A1": "REST"}})
    mutate(raw)
    with pytest.raises(AutoDecisionError):
        validate_auto_decision(
            raw, cycle_id="C1", stop_state="needs_clarification")


def test_normalize_review_result_requires_readonly_no_tools_independent():
    base = {
        "decision": {"protocol": DECISION_PROTOCOL},
        "reviewer": dict(REVIEWER),
        "usage": {"tokens_in": 1, "tokens_out": 2, "calls": 1},
    }
    result = normalize_review_result(base)
    assert result.reviewer["independent"] is True
    for key, value in (("readonly", False), ("tools", True),
                       ("independent", "yes")):
        bad = {
            "decision": base["decision"],
            "reviewer": {**REVIEWER, key: value},
            "usage": base["usage"],
        }
        with pytest.raises(AutoReviewError):
            normalize_review_result(bad)
    with pytest.raises(AutoReviewError):
        missing = dict(REVIEWER)
        missing.pop("independent")
        normalize_review_result({"decision": base["decision"],
                                 "reviewer": missing,
                                 "usage": base["usage"]})


def test_controller_requires_independent_reviewer_by_default(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "assume_requirements",
                  "answers": {"A1": "REST"}},
        reviewer={**REVIEWER, "independent": False}))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(tmp_path, store, full_auto=controller)
    result = driver.run(max_steps=1)
    assert result.status == "needs_clarification"
    assert len(reviewer.requests) == 2
    assert "independent" in reviewer.requests[1]["previous_feedback"][0]


def test_decision_review_needed_auto_resolves_and_continues(tmp_path):
    store, _saved = _seed(tmp_path)
    decision = _decision_record()
    calls = {"n": 0}

    def executor(request):
        calls["n"] += 1
        return StepOutcome(
            ok=True, evidence=("ev",),
            decisions=(decision,) if calls["n"] == 1 else ())

    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "resolve_decisions",
                  "choices": {"D1": "A"}}))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(
        tmp_path, store, full_auto=controller, executor=executor)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    assert "decision_review_needed" in [
        record.status for record in result.steps]
    assert driver.decision_queue.open_records() == ()
    record = next(r for r in driver.decision_queue.records if r.id == "D1")
    assert record.status == "confirmed"
    assert record.resolution_source == "t22_fullauto"
    events = [e for e in store.events() if e.kind == "decision.resolved"]
    assert events and events[-1].actor == "t22_fullauto"
    assert events[-1].data["source"] == "t22_fullauto"
    assert str(events[-1].data["approval"]).startswith("t22-fullauto:")
    request = reviewer.requests[0]
    assert request["stop_state"] == "decision_review_needed"
    assert "入口方案" in request["handoff"]
    assert "A 路径" in request["handoff"]
    assert "B 路径" in request["handoff"]


def test_auto_decision_override_triggers_rework_with_provenance(tmp_path):
    store, _saved = _seed(tmp_path)
    decision = _decision_record(rework={
        "B": ReworkEstimate(
            unaffected=(), affected=("T1",), scope="small",
            reason="rework T1"),
    })
    calls = {"n": 0}

    def executor(request):
        calls["n"] += 1
        return StepOutcome(
            ok=True, evidence=("ev",),
            decisions=(decision,) if calls["n"] == 1 else ())

    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "resolve_decisions",
                  "choices": {"D1": "B"}}))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(
        tmp_path, store, full_auto=controller, executor=executor)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    record = next(r for r in driver.decision_queue.records if r.id == "D1")
    assert record.status == "overridden"
    assert record.resolution_source == "t22_fullauto"
    events = [e for e in store.events() if e.kind == "decision.resolved"]
    assert events[-1].actor == "t22_fullauto"
    assert events[-1].data["affected_tasks"] == ["T1"]
    assert calls["n"] == 2
    assert store.load().tasks[0].status == "done"


def test_irreversible_decision_is_not_auto_resolved(tmp_path):
    store, _saved = _seed(tmp_path)
    decision = _decision_record(reversibility="irreversible")
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "resolve_decisions",
                  "choices": {"D1": "A"}}))
    controller = _controller(
        tmp_path, store, reviewer, max_review_rounds=1)
    driver = _driver(
        tmp_path, store, full_auto=controller,
        executor=lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(decision,)))
    result = driver.run(max_steps=1)
    assert result.status == "decision_review_needed"
    assert len(reviewer.requests) == 1
    record = next(r for r in driver.decision_queue.records if r.id == "D1")
    assert record.status == "tentative"
    assert not any(e.kind == "decision.resolved" for e in store.events())
    journal = (tmp_path / "t22_auto" / "journal.jsonl").read_text(
        encoding="utf-8")
    assert "不可逆" in journal and "review_rejected" in journal


def test_progress_review_needed_auto_accepts_and_continues(tmp_path):
    tasks = (
        Task("T1", title="task one", status="pending",
             verify="pytest tests/test_a.py", done_when="D1"),
        Task("T2", title="task two", status="pending",
             verify="pytest tests/test_a.py", done_when="D1"),
    )
    store, _saved = _seed(tmp_path, tasks=tasks)
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "accept_progress"},
        reason="reset progress checkpoint and continue"))
    controller = _controller(tmp_path, store, reviewer)
    driver = _driver(
        tmp_path, store, full_auto=controller, decision_step_limit=1)
    result = driver.run(max_steps=2)
    assert result.status == "completed"
    statuses = [record.status for record in result.steps]
    assert statuses.count("progress_review_needed") >= 1
    events = [e for e in store.events()
              if e.kind == "decision.progress_accepted"]
    assert events and all(e.actor == "t22_fullauto" for e in events)
    assert str(events[0].data["approval"]).startswith("t22-fullauto:")
    assert all(task.status == "done" for task in store.load().tasks)
    assert reviewer.requests[0]["stop_state"] == "progress_review_needed"


def test_runtime_and_cli_full_auto_are_explicit_opt_in(tmp_path, monkeypatch):
    (tmp_path / "enabled").mkdir()
    (tmp_path / "bad").mkdir()
    runtime = build_t15_runtime(
        tmp_path / "enabled", manifest=GateManifest(gates=()),
        call=lambda system, user, budget: {"text": "{}"},
        full_auto=True,
        full_auto_config=FullAutoConfig(enabled=True,
                                        require_independent=False),
        auto_reviewer=lambda request: {},
    )
    assert runtime.driver.full_auto is not None
    assert runtime.driver.full_auto.config.enabled is True
    with pytest.raises(ValueError, match="enabled=True"):
        build_t15_runtime(
            tmp_path / "bad", manifest=GateManifest(gates=()),
            call=lambda system, user, budget: {"text": "{}"},
            full_auto=True,
            full_auto_config=FullAutoConfig(enabled=False),
        )

    class FakeRuntime:
        def prepare(self, task, **kwargs):
            return type("P", (), {
                "status": "ready", "reason": "",
                "plan": type("Plan", (), {"revision": 1})(),
            })()

        def run(self, *, max_steps):
            return type("R", (), {
                "status": "completed",
                "steps": [type("S", (), {
                    "task_id": "T1", "status": "ok", "reason": ""})()],
            })()

    captured = {}
    monkeypatch.setattr(
        t15_cli, "build_t15_runtime",
        lambda *args, **kwargs: (captured.update(kwargs)
                                 or FakeRuntime()))
    monkeypatch.setattr(t15_cli, "load_manifest", lambda path: None)
    monkeypatch.setattr(t15_cli, "load_env_file", lambda path=None: None)
    code = t15_cli.main([
        "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
        "--yes", "--run", "--max-steps", "2", "--full-auto",
        "--full-auto-max-cycles", "4",
    ])
    assert code == 0
    assert captured["full_auto"] is True
    assert captured["full_auto_config"].enabled is True
    assert captured["full_auto_config"].max_cycles == 4
    with pytest.raises(SystemExit) as excinfo:
        t15_cli.main([
            "fix task", "--root", str(tmp_path), "--manifest", "m.yaml",
            "--yes", "--full-auto",
        ])
    assert excinfo.value.code == 2


def test_full_auto_review_is_cross_logged_to_runtime_log(tmp_path):
    _requirements(tmp_path)
    store, _saved = _seed(
        tmp_path,
        tasks=(Task("T1", title="wire api", status="pending",
                    verify="pytest tests/test_a.py",
                    requirement_refs=("A1",), done_when="D1"),))
    log = RuntimeLog(tmp_path, run_id="r")
    reviewer = FakeReviewer(lambda request, _n: _wrap(
        request, {"kind": "assume_requirements",
                  "answers": {"A1": "REST"}}))
    controller = _controller(tmp_path, store, reviewer, runtime_log=log)
    driver = _driver(
        tmp_path, store, full_auto=controller, runtime_log=log)
    result = driver.run(max_steps=1)
    assert result.status == "completed"
    reviews = [event for event in log.events()
               if event["event"] == "review.run"
               and event["source"] == "t22_full_auto"]
    assert len(reviews) == 1
    assert reviews[0]["data"]["verdict"] == "apply"
    assert reviews[0]["data"]["action"] == "assume_requirements"
    assert reviews[0]["data"]["reviewer"]["session"] == (
        "independent-process:4242")
    assert reviews[0]["plan_revision"] == 1
    assert reviews[0]["data"]["archive_path"].endswith(".json")
    assert (tmp_path / "runtime.events.jsonl").is_file()


@pytest.mark.parametrize(
    "status", ["human_review_needed", "review_blocked", "review_failed"])
def test_o4_human_stops_are_stop_only_and_build_handoff(tmp_path, status):
    store, saved = _seed(tmp_path)
    request = {"cycle_id": "C1", "stop_state": status}
    decision = validate_auto_decision(
        _decision(request, {"kind": "stop"}, verdict="stop",
                  reason="交人工处理"),
        cycle_id="C1", stop_state=status)
    assert decision.action == "stop"
    with pytest.raises(AutoDecisionError, match="不在本状态允许列表"):
        validate_auto_decision(
            _decision(request, {
                "kind": "assume_requirements",
                "answers": {"A1": "REST"},
            }),
            cycle_id="C1", stop_state=status)
    document = MarkdownHandoffBuilder(tmp_path).build(
        _driver(tmp_path, store), cycle_id="T22-" + status,
        status=status, reason="O4 human required",
        plan=saved)
    assert "O4" in document.content
    assert list(ACTION_BY_STOP[status]) == ["stop"]


def test_t22_handoff_lists_pending_hitl_requests(tmp_path):
    store, saved = _seed(tmp_path)
    gate = HitlGate(tmp_path, mode="ask", run_id="hitl-handoff")
    outcome = gate.require(OperationRequest(
        "file.write", {"path": "src/a.py"},
        side_effect="local", reversible=True))
    assert outcome.status == "pending" and outcome.request_id
    document = MarkdownHandoffBuilder(tmp_path).build(
        _driver(tmp_path, store), cycle_id="T22-hitl",
        status="human_review_needed", reason="HITL pending",
        plan=saved)
    assert "HITL 待处理/阻塞请求" in document.content
    assert outcome.request_id in document.content
    assert "status=pending" in document.content
    assert "src/a.py" in document.content


def test_t22_handoff_lists_open_review_queue(tmp_path):
    store, saved = _seed(tmp_path)
    driver = _driver(tmp_path, store)
    item = driver.review_queue.add_blocked(
        "T1", saved.revision, {"verdict": "NARROW"},
        reason="needs human review")
    document = MarkdownHandoffBuilder(tmp_path).build(
        driver, cycle_id="T22-review-queue",
        status="human_review_needed", reason="review blocked",
        plan=saved)
    assert "待处理 review_queue" in document.content
    assert item.id in document.content
    assert "needs human review" in document.content
