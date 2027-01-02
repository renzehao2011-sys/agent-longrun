"""T15 driver: prepared plan -> evidence/gate -> completion and next NOW."""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import pytest

from decision_gate import (
    DecisionQueue,
    DecisionRecord,
    Option,
    ReworkEstimate,
)
from cost_ledger import CostLedger
from decision_store import DecisionStore
from gate_adapter import Gate, GateManifest
from plan_state import Plan, PlanStore, Task
from planning_loop import PlanDraft
from t15_driver import ShortPlan, StepOutcome, StepRecord, T15Driver
from ask_queue import append_assumed_decisions
from human_queue import collect_human_items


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


def _draft() -> PlanDraft:
    return PlanDraft(
        plan="P1", goal="把 add 改对", plan_id="P1",
        done_when=("D1", "D2"), framework="F1", key_nodes=("M1",),
        budget={"rounds": 3}, now="T1", next=("T2",),
        tasks=(
            Task("T1", status="pending", done_when="D1",
                 verify="pytest -q"),
            Task("T2", status="pending", hard_deps=("T1",), done_when="D2",
                 verify="pytest -q"),
        ),
    )


def _prepare(driver, *, confirm=True, draft=None):
    return driver.prepare(
        "把 add 改对",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: (
            draft or _draft()),
        confirm=lambda draft: confirm,
    )


def _report(*, review_id="R1", verdict="PROCEED"):
    return {
        "protocol": "checkpoint-review-v1",
        "review_id": review_id,
        "reviewer": {"model": "stub", "session": "s1", "readonly": True},
        "node": {"id": "T1", "kind": "key_node", "plan_revision": 1},
        "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
        "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
        "findings": [],
        "preserve": [],
        "assumption_check": [],
        "not_reviewed": [],
        "unverified": [],
        "human_required": False,
        "verdict": verdict,
        "summary": "reviewed",
    }


def test_initial_plan_normalizes_plan_id_parent():
    draft = replace(_draft(), tasks=(
        Task("T1", status="pending", parent="P1", done_when="D1",
             verify="pytest -q"),
        Task("T2", status="pending", parent="P1", hard_deps=("T1",),
             done_when="D2", verify="pytest -q"),
    ))
    plan = T15Driver._plan_from_draft(draft)
    assert [task.parent for task in plan.tasks] == ["", ""]


def test_initial_plan_rejects_unknown_parent():
    draft = replace(_draft(), tasks=(
        Task("T1", status="pending", parent="NOPE", done_when="D1",
             verify="pytest -q"),
    ))
    with pytest.raises(Exception, match="parent"):
        T15Driver._plan_from_draft(draft)


def test_prepare_records_source_task_for_executor(tmp_path):
    store = PlanStore(tmp_path)
    seen = []
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: seen.append(request) or StepOutcome(
            ok=True, evidence=("ev",)),
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert seen[0].source_task == "把 add 改对"


def _decision(decision_id="D1", *, impact="medium"):
    return DecisionRecord(
        id=decision_id,
        title=f"决策 {decision_id}",
        question="选 A 还是 B？",
        options=(Option("A", "A 路径"), Option("B", "B 路径")),
        recommendation="A",
        impact=impact,
        assumption="按 A 继续",
    )


def test_prepare_then_two_steps_complete(tmp_path):
    store = PlanStore(tmp_path)
    seen = []

    def executor(request):
        seen.append((request.task.id, request.plan.revision,
                     request.window["now"]))
        return StepOutcome(
            ok=True, evidence=(f"test:{request.task.id}",),
            changed_paths=("src/a.py",),
        )

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor)
    prepared = _prepare(driver)
    assert prepared.status == "ready"
    assert prepared.plan.revision == 1
    assert store.exists()
    assert store.load().now == "T1"

    result = driver.run(max_steps=2)
    assert result.status == "completed"
    assert [record.status for record in result.steps] == ["ok", "ok"]
    assert [request[0] for request in seen] == ["T1", "T2"]
    final = store.load()
    assert all(task.status == "done" for task in final.tasks)
    assert final.now == ""
    assert final.tasks[0].evidence == ("test:T1",)


def test_gate_failure_leaves_task_active(tmp_path):
    store = PlanStore(tmp_path)
    manifest = GateManifest(gates=(
        Gate("fail", ("python3", "-c", "import sys; sys.exit(2)"),
             scope=("src/**",)),
    ))
    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "gate_failed"
    plan = store.load()
    assert plan.now == "T1"
    assert plan.tasks[0].status == "active"
    assert not plan.tasks[0].evidence


def test_executor_without_evidence_is_not_done(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "failed"
    assert "evidence" in record.reason
    assert store.load().tasks[0].status == "active"


def test_rejected_plan_is_not_saved(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    outcome = _prepare(driver, confirm=False)
    assert outcome.status == "rejected"
    assert not store.exists()


def test_driver_calls_reviewer_after_gate_before_done(tmp_path):
    store = PlanStore(tmp_path)
    seen = []

    def reviewer(request):
        seen.append((request.node_id, request.node_kind, request.layer,
                     request.trigger, request.gate))
        return _report()

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        reviewer=reviewer,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "ok" and record.review["verdict"] == "PROCEED"
    assert seen[0][0] == "T1"
    assert seen[0][1:4] == ("key_node", "step", "marked_done")
    assert (tmp_path / "reviews" / "R1.json").is_file()
    assert store.load().tasks[0].status == "done"


def test_driver_passes_verify_test_file_as_read_only_evidence(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "def test_a():\n    assert True\n", encoding="utf-8")
    store = PlanStore(tmp_path)
    seen = {}

    def reviewer(request):
        seen["evidence_paths"] = request.evidence_paths
        return _report()

    draft = replace(
        _draft(),
        tasks=(
            Task("T1", status="pending", done_when="D1",
                 verify="pytest tests/test_a.py"),
            Task("T2", status="pending", hard_deps=("T1",),
                 done_when="D2", verify="pytest -q"),
        ),
    )
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        reviewer=reviewer,
    )
    assert _prepare(driver, draft=draft).status == "ready"
    assert driver.run_step().status == "ok"
    assert seen["evidence_paths"] == ("tests/test_a.py",)


def test_review_block_leaves_task_active(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        reviewer=lambda request: _report(verdict="BLOCK"),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "review_blocked"
    assert record.review["verdict"] == "BLOCK"
    plan = store.load()
    assert plan.tasks[0].status == "active"
    assert plan.now == "T1"


def test_milestone_review_waits_until_all_tasks_done(tmp_path):
    store = PlanStore(tmp_path)
    calls = []

    def reviewer(request):
        calls.append((request.node_id, request.node_kind, request.layer,
                      request.trigger))
        return _report()

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=reviewer,
        review_mode="milestone",
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert calls == []
    assert driver.run_step().status == "ok"
    assert calls == [("T2", "milestone", "milestone", "milestone")]


def test_driver_skips_review_when_reviewer_not_configured(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "ok"
    assert record.review is None
    assert not (tmp_path / "reviews").exists()


def test_review_failure_is_fail_closed_and_task_stays_active(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=lambda request: (_ for _ in ()).throw(
            RuntimeError("reviewer unavailable")),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "review_failed"
    plan = store.load()
    assert plan.tasks[0].status == "active"
    assert "reviewer unavailable" in record.reason


def test_review_failure_resumes_review_without_reexecuting(tmp_path):
    store = PlanStore(tmp_path)
    executions = []
    reviews = []

    def executor(request):
        executions.append(request.task.id)
        return StepOutcome(ok=True, evidence=("ev",))

    def reviewer(request):
        reviews.append(request.node_id)
        if len(reviews) == 1:
            raise RuntimeError("temporary reviewer failure")
        return _report()

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        executor, reviewer=reviewer,
    )
    assert _prepare(driver).status == "ready"
    first = driver.run_step()
    assert first.status == "review_failed"
    assert executions == ["T1"]
    assert (tmp_path / "review.pending.json").is_file()
    assert [item.kind for item in driver.review_queue.open_items()] == [
        "review_failed"
    ]

    second = driver.run_step()
    assert second.status == "ok"
    assert executions == ["T1"]
    assert reviews == ["T1", "T1"]
    assert store.load().tasks[0].status == "done"
    assert not (tmp_path / "review.pending.json").exists()
    assert driver.review_queue.open_items() == ()


def test_review_human_required_stops_even_on_proceed(tmp_path):
    store = PlanStore(tmp_path)
    report = _report()
    report["human_required"] = True
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=lambda request: dict(report),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "human_review_needed"
    assert record.review["human_required"] is True
    assert store.load().tasks[0].status == "active"
    assert [item.kind for item in driver.review_queue.open_items()] == [
        "review_blocked"
    ]


def test_hitl_pending_executor_result_becomes_human_review(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=False,
            note=(
                "verify=FAIL(E_NOT_ALLOWED): HITL pending R1: "
                "human approval required request_id=H-1"),
        ),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "human_review_needed"
    assert "H-1" in record.reason
    assert store.load().tasks[0].status == "active"


def test_source_rollback_restores_pre_image(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    path = src / "a.py"
    path.write_text("old\n", encoding="utf-8")

    def executor(request):
        path.write_text("new\n", encoding="utf-8")
        return StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",),
            pre_images=(("src/a.py", b"old\n"),),
            post_images=(("src/a.py", b"new\n"),),
        )

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor)
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert path.read_text(encoding="utf-8") == "new\n"
    rolled = driver.rollback_tasks(("T1",))
    assert rolled.restored == ("src/a.py",)
    assert path.read_text(encoding="utf-8") == "old\n"


def test_review_revert_rolls_back_source(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    path = src / "a.py"
    path.write_text("old\n", encoding="utf-8")

    def executor(request):
        path.write_text("new\n", encoding="utf-8")
        return StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",),
            pre_images=(("src/a.py", b"old\n"),),
            post_images=(("src/a.py", b"new\n"),),
        )

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
        reviewer=lambda request: _report(verdict="REVERT"),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "review_blocked"
    assert path.read_text(encoding="utf-8") == "old\n"
    assert not (tmp_path / "review.pending.json").exists()


def test_human_accept_resumes_blocked_review_without_executor(tmp_path):
    executions = []

    def executor(request):
        executions.append(request.task.id)
        return StepOutcome(ok=True, evidence=("ev",))

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
        reviewer=lambda request: _report(verdict="ASK_ME"),
    )
    assert _prepare(driver).status == "ready"
    first = driver.run_step()
    assert first.status == "review_blocked"
    item = driver.review_queue.open_items()[0]
    assert executions == ["T1"]

    second = driver.accept_review(item.id, "范围与实现已人工核对")
    assert second.status == "ok"
    assert executions == ["T1"]
    assert store.load().tasks[0].status == "done"
    assert driver.review_queue.open_items() == ()
    assert not (tmp_path / "review.pending.json").exists()


def test_human_accept_restores_reviewer_for_later_tasks(tmp_path):
    reviews = []

    def reviewer(request):
        reviews.append(request.node_id)
        report = _report(review_id=request.review_id, verdict="ASK_ME")
        report["node"] = {
            "id": request.node_id, "kind": "key_node",
            "plan_revision": request.plan_revision,
        }
        return report

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        reviewer=reviewer,
    )
    assert _prepare(driver).status == "ready"
    first = driver.run_step()
    assert first.status == "review_blocked"
    item = driver.review_queue.open_items()[0]
    accepted = driver.accept_review(item.id, "人工接受 T1")
    assert accepted.status == "ok"
    assert driver.reviewer is reviewer
    second = driver.run_step()
    assert second.status == "review_blocked"
    assert reviews == ["T1", "T2"]


def test_human_accept_restores_reviewer_on_failure_paths(tmp_path):
    for mode in ("raise", "non_ok"):
        run_dir = tmp_path / mode
        run_dir.mkdir()
        reviews = []

        def reviewer(request):
            reviews.append(request.node_id)
            report = _report(review_id=request.review_id, verdict="ASK_ME")
            report["node"] = {
                "id": request.node_id, "kind": "key_node",
                "plan_revision": request.plan_revision,
            }
            return report

        store = PlanStore(run_dir)
        driver = T15Driver(
            run_dir, store, GateManifest(gates=()),
            lambda request: StepOutcome(ok=True, evidence=("ev",)),
            reviewer=reviewer,
        )
        assert _prepare(driver).status == "ready"
        assert driver.run_step().status == "review_blocked"
        item = driver.review_queue.open_items()[0]
        if mode == "raise":
            def boom():
                raise RuntimeError("accepted review step failed")

            driver.run_step = boom
            with pytest.raises(RuntimeError, match="accepted review step failed"):
                driver.accept_review(item.id, "人工接受")
        else:
            driver.run_step = lambda: StepRecord(
                "failed", driver.store.load(), "T1", reason="boom")
            result = driver.accept_review(item.id, "人工接受")
            assert result.status == "failed"
        assert driver.reviewer is reviewer
        assert driver.review_queue.open_items()


def test_every_step_review_uses_step_gate_layer(tmp_path):
    layers = []
    passed_flags = []

    def reviewer(request):
        layers.append(request.layer)
        passed_flags.append(request.gate.passed)
        report = _report(
            review_id=request.review_id,
            verdict="PROCEED" if request.gate.passed else "NARROW",
        )
        report["node"] = {
            "id": request.node_id, "kind": "key_node",
            "plan_revision": request.plan_revision,
        }
        report["gate"]["status"] = "pass" if request.gate.passed else "fail"
        return report

    manifest = GateManifest(gates=(
        Gate(
            name="gate_a",
            command=("python3", "-c", "import sys; sys.exit(0)"),
            scope=("src/a.py",),
        ),
        Gate(
            name="gate_b",
            command=("python3", "-c", "import sys; sys.exit(1)"),
            scope=("src/b.py",),
        ),
    ))
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, manifest,
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        reviewer=reviewer,
        review_mode="every_step",
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert layers == ["step"]
    assert passed_flags == [True]
    assert store.load().tasks[0].status == "done"


def test_human_reject_rolls_back_and_clears_pending(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    path = src / "a.py"
    path.write_text("old\n", encoding="utf-8")

    def executor(request):
        path.write_text("new\n", encoding="utf-8")
        return StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",),
            pre_images=(("src/a.py", b"old\n"),),
            post_images=(("src/a.py", b"new\n"),),
        )

    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
        reviewer=lambda request: _report(verdict="ASK_ME"),
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "review_blocked"
    item = driver.review_queue.open_items()[0]
    rolled = driver.reject_review(item.id, "需要改实现")
    assert rolled.restored == ("src/a.py",)
    assert path.read_text(encoding="utf-8") == "old\n"
    assert not (tmp_path / "review.pending.json").exists()
    assert driver.review_queue.open_items() == ()
    assert store.load().tasks[0].status == "active"


def test_human_decision_override_reverts_plan_tasks(tmp_path):
    decision = DecisionRecord(
        id="D1", title="入口方案", question="A 还是 B？",
        options=(Option("A", "A 路径"), Option("B", "B 路径")),
        recommendation="A", impact="high", affected=("T1",),
        rework={"B": ReworkEstimate(
            unaffected=(), affected=("T1",), scope="small",
            reason="退回入口改动",
        )},
    )
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(decision,)),
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "decision_review_needed"
    resolved = driver.resolve_decision("D1", "B", "人工选择 B")
    assert resolved.status == "overridden"
    plan = store.load()
    assert plan.now == "T1"
    assert plan.tasks[0].status == "pending"


def test_assumed_decision_can_be_backfilled_from_ask_queue(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    assert _prepare(driver).status == "ready"
    decision = _decision("D1")
    driver.decision_queue.add(decision)
    driver.decision_queue.resolve("D1", "A", source="assume")
    driver._persist_decisions()
    append_assumed_decisions(
        tmp_path / "ASK_QUEUE.md", (decision,), "headless")
    resolved = driver.resolve_decision("D1", "B", "人工复核后改选")
    assert resolved.status == "overridden"
    ask = (tmp_path / "ASK_QUEUE.md").read_text(encoding="utf-8")
    assert "人工回答：B" in ask and "状态：resolved" in ask
    assert collect_human_items(tmp_path) == ()


def test_short_replan_preserves_done_and_adds_next_tasks(tmp_path):
    store = PlanStore(tmp_path)
    done_task = Task("T1", status="done", done_when="D1",
                     evidence=("old-ev",))
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1", "D2"),
        big_step="S1", now="", tasks=(done_task,),
    )
    store.save(plan, actor="seed")

    def short(request):
        assert request.reason == "test"
        assert request.window["now"] == ""
        return ShortPlan(
            tasks=(Task("T2", status="pending", done_when="D2",
                       verify="pytest -q"),),
            big_step="S2", now="T2",
        )

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=short,
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "ready"
    updated = store.load()
    assert [task.id for task in updated.tasks] == ["T1", "T2"]
    assert updated.tasks[0].evidence == ("old-ev",)
    assert updated.tasks[1].status == "pending"
    assert updated.big_step == "S2" and updated.now == "T2"


def test_replan_records_window_projection_and_rejects_unanswered_requirements(
    tmp_path,
):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1", "D2"),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(
            tasks=(Task("T2", status="pending", done_when="D2",
                        verify="pytest -q", requirement_refs=("A1",)),),
            now="T2",
        ),
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "needs_clarification"
    assert "未回答需求" in outcome.reason
    assert any(event.kind == "window.projected"
               for event in store.events())
    assert any(event.kind == "replan.requirements_missing"
               for event in store.events())


def test_replan_optional_review_and_audit_events(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1", "D2"),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store.save(plan, actor="seed")

    def short(request):
        return ShortPlan(
            tasks=(Task("T2", status="pending", done_when="D2",
                        verify="pytest -q"),),
            big_step="S2", now="T2",
        )

    rejected = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=short,
        replan_reviewer=lambda request: {
            "approved": False, "reason": "scope too broad"},
    )
    outcome = rejected.replan(reason="test")
    assert outcome.status == "needs_clarification"
    assert "scope too broad" in outcome.reason
    assert store.load().revision == 1
    assert any(event.kind == "replan.rejected"
               for event in store.events())

    approved = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=short,
        replan_reviewer=lambda request: {
            "approved": True, "reason": "ok"},
    )
    outcome = approved.replan(reason="test")
    assert outcome.status == "ready"
    applied = [
        event for event in store.events()
        if event.kind == "replan.applied"
    ]
    assert applied
    assert applied[-1].data["new_task_ids"] == ["T2"]
    assert applied[-1].data["reviewed"] is True
    assert applied[-1].data["scope_changed"] is True
    assert applied[-1].data["scope_diff"]["added_tasks"] == ["T2"]
    assert applied[-1].data["scope_diff"]["big_step_changed"] is True


def test_replan_limits_return_budget_exhausted(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store.save(plan, actor="seed")
    store.append_event("replan.applied", actor="seed", data={})
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(),
        max_replans=1,
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "budget_exhausted"
    assert "replan 次数上限" in outcome.reason

    driver2 = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(),
        max_replan_streak=1,
    )
    driver2._replan_streak = 1
    outcome = driver2.replan(reason="test")
    assert outcome.status == "budget_exhausted"
    assert "连续 replan 次数上限" in outcome.reason


def test_replan_streak_recovers_from_plan_events(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store.save(plan, actor="seed")
    store.append_event("replan.applied", actor="seed", data={})
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(),
        max_replan_streak=1,
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "budget_exhausted"
    assert "连续 replan 次数上限" in outcome.reason


def test_short_replan_gaps_do_not_save(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="目标", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    saved = store.save(plan, actor="seed")
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(gaps=("需要先确认",)),
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "needs_clarification"
    assert outcome.gaps == ("需要先确认",)
    assert store.load() == saved


def test_run_replans_next_big_step_until_empty(tmp_path):
    store = PlanStore(tmp_path)
    calls = []

    def short(request):
        calls.append(request.reason)
        if len(calls) == 1:
            return ShortPlan(
                tasks=(Task("T2", status="pending", done_when="D2",
                            verify="pytest -q"),),
                big_step="S2", now="T2",
            )
        return ShortPlan()

    def executor(request):
        return StepOutcome(ok=True, evidence=(f"ev:{request.task.id}",))

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        executor, short_planner=short,
    )
    draft = _draft()
    draft = PlanDraft(
        plan=draft.plan, goal=draft.goal, plan_id=draft.plan_id,
        done_when=("D1", "D2"), framework=draft.framework,
        budget={"rounds": 3}, now="T1",
        tasks=(Task("T1", status="pending", done_when="D1",
                    verify="pytest -q"),),
    )
    prepared = driver.prepare(
        "把 add 改对",
        questioner=lambda task, root, *, plan="", gaps=None: [],
        clarifier=lambda *args, **kwargs: FakeClarify(),
        planner=lambda task, root, *, plan, gaps, round_no, clarification: draft,
        confirm=lambda draft: True,
    )
    assert prepared.status == "ready"
    result = driver.run(max_steps=3)
    assert result.status == "completed"
    assert calls == ["window_exhausted", "window_exhausted"]
    assert [task.id for task in store.load().tasks] == ["T1", "T2"]
    assert all(task.status == "done" for task in store.load().tasks)


def test_driver_batches_decisions_and_records_review(tmp_path):
    store = PlanStore(tmp_path)
    decisions = tuple(_decision(f"D{i}") for i in (1, 2, 3))
    review_packages = []

    def review_decisions(package):
        review_packages.append(package)
        return {"D1": "A", "D2": "B", "D3": "A"}

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=decisions),
        decision_queue=DecisionQueue(), decision_reviewer=review_decisions,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "rework_required"
    assert review_packages[0].trigger.kind == "batch"
    assert [d.id for d in review_packages[0].decisions] == ["D1", "D2", "D3"]
    assert record.decisions == {"D1": "A", "D2": "B", "D3": "A"}
    assert [(d.id, d.status) for d in driver.decision_queue.records] == [
        ("D1", "confirmed"), ("D2", "overridden"), ("D3", "confirmed")]
    assert any(event.kind == "decision.reviewed" for event in store.events())


def test_critical_decision_without_reviewer_stops_for_review(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(
                _decision("D1", impact="high"),)),
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "decision_review_needed"
    assert "critical" in record.reason
    assert driver.decision_queue.records[0].status == "tentative"


def test_step_limit_progress_review_has_no_decisions(tmp_path):
    store = PlanStore(tmp_path)
    seen = []

    def review_progress(package):
        seen.append(package)
        return {}

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        decision_step_limit=1, decision_reviewer=review_progress,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "ok"
    assert seen[0].trigger.kind == "progress"
    assert seen[0].decisions == ()
    assert seen[0].trigger.pending_not_due == ()
    assert any(event.kind == "decision.progress_reviewed"
               for event in store.events())


def test_milestone_done_triggers_progress_without_packaging_open_decision(
    tmp_path,
):
    store = PlanStore(tmp_path)
    seen = []

    def executor(request):
        decisions = (_decision("D1"),) if request.task.id == "T1" else ()
        return StepOutcome(
            ok=True, evidence=("ev",), decisions=decisions)

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
        decision_reviewer=lambda package: seen.append(package) or {},
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert seen == []
    assert driver.run_step().status == "ok"
    assert len(seen) == 1
    assert seen[0].trigger.kind == "progress"
    assert "milestone done" in seen[0].trigger.reason
    assert seen[0].decisions == ()
    assert seen[0].trigger.pending_not_due == ("D1",)
    assert driver.decision_queue.records[0].status == "tentative"
    assert driver.run_step().status == "idle"
    assert len(seen) == 1


def test_budget_exhausted_triggers_progress_once_after_step(tmp_path):
    store = PlanStore(tmp_path)
    seen = []

    def executor(request):
        decisions = (_decision("D1"),) if request.task.id == "T1" else ()
        return StepOutcome(
            ok=True, evidence=("ev",), decisions=decisions)

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()), executor,
        decision_reviewer=lambda package: seen.append(package) or {},
    )
    assert _prepare(
        driver, draft=replace(_draft(), budget={"rounds": 1})).status == "ready"
    assert driver.run_step().status == "ok"
    assert len(seen) == 1
    assert seen[0].trigger.kind == "progress"
    assert "budget exhausted" in seen[0].trigger.reason
    assert seen[0].decisions == ()
    assert seen[0].trigger.pending_not_due == ("D1",)
    assert driver.run_step().status == "budget_exhausted"
    assert len(seen) == 1


def test_progress_threshold_does_not_retrigger_every_step(tmp_path):
    store = PlanStore(tmp_path)
    seen = []
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        decision_step_limit=2,
        decision_reviewer=lambda package: seen.append(package) or {},
    )
    tasks = tuple(
        Task(f"T{i}", status="pending",
             done_when="D1" if i % 2 else "D2", verify="pytest -q")
        for i in range(1, 5)
    )
    assert _prepare(
        driver,
        draft=replace(_draft(), tasks=tasks, budget={"rounds": 10}),
    ).status == "ready"
    assert driver.run_step().status == "ok"
    assert driver.run_step().status == "ok"
    assert len(seen) == 1
    assert driver.run_step().status == "ok"
    assert len(seen) == 1


def test_progress_without_reviewer_stops_for_progress_check(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        decision_artifact_limit=1,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "progress_review_needed"
    assert store.load().tasks[0].status == "done"


def test_driver_writes_bilingual_operation_log_with_rollback(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    log = (tmp_path / "run.log.md").read_text(encoding="utf-8")
    assert "用户确认了初始规划" in log
    assert "User confirmed the initial plan" in log
    assert "开始执行任务 T1" in log
    assert "Started task T1" in log
    assert "任务 T1 完成" in log and "Task T1 completed" in log
    assert "**回滚提示（中文）**" in log and "**Rollback (English)**" in log
    assert "plan.history/plan-r" in log


def test_driver_persists_and_restores_decision_state(tmp_path):
    store = PlanStore(tmp_path)
    first = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(
                _decision("D1", impact="high"),)),
    )
    assert _prepare(first).status == "ready"
    assert first.run_step().status == "decision_review_needed"
    persisted = DecisionStore(tmp_path).load()
    assert [d.id for d in persisted.queue.records] == ["D1"]
    assert persisted.steps == 1

    # A fresh driver in the same run root reloads the open decision and counters.
    second = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    assert [d.id for d in second.decision_queue.records] == ["D1"]
    assert second.decision_steps == 1


def test_headless_batch_assumes_and_writes_ask_queue(tmp_path):
    store = PlanStore(tmp_path)
    decisions = tuple(_decision(f"D{i}") for i in (1, 2, 3))
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=decisions),
        headless=True,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "ok"
    assert [(d.id, d.status, d.resolution_source)
            for d in driver.decision_queue.records] == [
        ("D1", "confirmed", "assume"),
        ("D2", "confirmed", "assume"),
        ("D3", "confirmed", "assume"),
    ]
    ask = (tmp_path / "ASK_QUEUE.md").read_text(encoding="utf-8")
    assert "## D1" in ask and "来源：ASSUME" in ask
    assert any(event.kind == "decision.assumed" for event in store.events())


def test_headless_critical_does_not_auto_assume(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",),
            decisions=(_decision("D1", impact="high"),)),
        headless=True,
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "decision_review_needed"
    assert driver.decision_queue.records[0].status == "tentative"


def test_headless_progress_continues_without_reviewer(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/a.py",)),
        decision_step_limit=1, headless=True,
    )
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"


def test_budget_rounds_stops_next_step(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    assert _prepare(
        driver, draft=replace(_draft(), budget={"rounds": 1})).status == "ready"
    assert driver.run_step().status == "ok"
    record = driver.run_step()
    assert record.status == "budget_exhausted"
    assert "rounds" in record.reason


def test_budget_tokens_stops_next_step(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), tokens_used=5),
    )
    assert _prepare(
        driver, draft=replace(_draft(), budget={"tokens": 5})).status == "ready"
    assert driver.run_step().status == "ok"
    record = driver.run_step()
    assert record.status == "budget_exhausted"
    assert "tokens" in record.reason


def test_budget_token_warning_is_logged_once(tmp_path):
    store = PlanStore(tmp_path)
    ledger = CostLedger(tmp_path)
    ledger.record("planner", "stub", {"tokens_out": 8}, 1.0)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        cost_ledger=ledger,
    )
    assert _prepare(
        driver, draft=replace(_draft(), budget={"tokens": 10})).status == "ready"
    assert driver.run_step().status == "ok"
    assert driver.run_step().status == "ok"
    log = (tmp_path / "run.log.md").read_text(encoding="utf-8")
    assert log.count("成本预警") == 1


def test_plan_draft_adds_task_done_when_to_global_criteria(tmp_path):
    store = PlanStore(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    draft = replace(
        _draft(), done_when=("D1",),
        tasks=(
            Task("T1", done_when="task-specific criterion", verify="pytest -q"),
            Task("T2", hard_deps=("T1",), done_when="D2", verify="pytest -q"),
        ),
    )
    assert _prepare(driver, draft=draft).status == "ready"
    plan = store.load()
    assert "task-specific criterion" in plan.done_when
    assert "D2" in plan.done_when


def test_user_override_reverts_plan_and_requires_rework(tmp_path):
    store = PlanStore(tmp_path)
    decision = DecisionRecord(
        id="D1", title="入口方案", question="A 还是 B？",
        options=(Option("A", "A 路径"), Option("B", "B 路径")),
        recommendation="A", impact="high", affected=("T1",),
        rework={"B": ReworkEstimate(
            unaffected=(), affected=("T1",), scope="small",
            reason="退回入口改动",
        )},
    )
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=True, evidence=("ev",), decisions=(decision,)),
        decision_reviewer=lambda package: {"D1": "B"},
    )
    assert _prepare(driver).status == "ready"
    record = driver.run_step()
    assert record.status == "rework_required"
    plan = store.load()
    assert plan.now == "T1"
    assert [task.id for task in plan.tasks[:2]] == ["T1", "T2"]
    assert all(task.status == "pending" for task in plan.tasks[:2])
    assert all(not task.evidence for task in plan.tasks[:2])
    assert any(event.kind == "decision.rework" for event in store.events())


def test_driver_runs_single_active_task_when_now_empty(tmp_path):
    store = PlanStore(tmp_path)
    plan = Plan(
        plan_id="P1", goal="g", done_when=("D1", "D2"), now="",
        tasks=(
            Task("T1", status="active", done_when="D1", verify="pytest -q"),
            Task("T2", status="pending", hard_deps=("T1",),
                 done_when="D2", verify="pytest -q"),
        ),
    )
    store.save(plan, actor="seed")
    seen = []
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: seen.append(request.task.id) or StepOutcome(
            ok=True, evidence=("ev",)),
    )
    record = driver.run_step()
    assert record.status == "ok"
    assert record.task_id == "T1"
    assert seen == ["T1"]


def test_rollback_earlier_task_ignores_unrelated_source_history(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    a = src / "a.py"
    b = src / "b.py"
    a.write_text("a old\n", encoding="utf-8")
    b.write_text("b old\n", encoding="utf-8")

    def executor(request):
        if request.task.id == "T1":
            a.write_text("a new\n", encoding="utf-8")
            # 模拟旧 executor：在 pre/post 中带上同一 allowlist 的无关文件。
            return StepOutcome(
                ok=True, evidence=("ev",), changed_paths=("src/a.py",),
                pre_images=(("src/a.py", b"a old\n"), ("src/b.py", b"b old\n")),
                post_images=(("src/a.py", b"a new\n"), ("src/b.py", b"b old\n")),
            )
        b.write_text("b new\n", encoding="utf-8")
        return StepOutcome(
            ok=True, evidence=("ev",), changed_paths=("src/b.py",),
            pre_images=(("src/b.py", b"b old\n"),),
            post_images=(("src/b.py", b"b new\n"),),
        )

    store = PlanStore(tmp_path)
    driver = T15Driver(tmp_path, store, GateManifest(gates=()), executor)
    assert _prepare(driver).status == "ready"
    assert driver.run_step().status == "ok"
    assert driver.run_step().status == "ok"
    rolled = driver.rollback_tasks(("T1",))
    assert rolled.restored == ("src/a.py",)
    assert not rolled.conflicts
    assert a.read_text(encoding="utf-8") == "a old\n"
    assert b.read_text(encoding="utf-8") == "b new\n"
