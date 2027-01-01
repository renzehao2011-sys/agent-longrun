"""T19 structured goal drift: mapping, persistence, levels and driver hooks."""
from __future__ import annotations

from dataclasses import replace

import pytest

from gate_adapter import GateManifest
from goal_drift import (
    DriftPolicy,
    DriftReport,
    GoalDriftMonitor,
    LEVEL_HUMAN,
    LEVEL_OK,
    LEVEL_REVISE,
    LEVEL_WARN,
)
from plan_state import ApprovalRequired, Plan, PlanStore, Task
from t15_driver import ShortPlan, StepOutcome, T15Driver


def _plan(**overrides):
    base = Plan(
        plan_id="P1", goal="目标", done_when=("D1", "D2"),
        now="T1",
        tasks=(
            Task("T1", status="pending", done_when="D1", verify="pytest -q"),
            Task("T2", status="pending", done_when="D2", verify="pytest -q"),
        ),
    )
    return replace(base, **overrides)


def _seed(tmp_path, plan=None):
    store = PlanStore(tmp_path)
    return store, store.save(plan or _plan(), actor="seed")


def test_monitor_normal_multi_criteria_does_not_warn(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    first = monitor.observe(saved)
    assert first.level == LEVEL_OK
    assert first.mapped == ("D1",)
    second = monitor.observe(saved)
    assert second.level == LEVEL_OK
    state = monitor.load_state()
    assert state is not None and state.unmapped_streak == 0


def test_monitor_uses_ready_task_when_plan_now_is_empty(tmp_path):
    store, saved = _seed(tmp_path, _plan(now=""))
    monitor = GoalDriftMonitor(tmp_path, store=store)
    report = monitor.observe(saved)
    assert report.level == LEVEL_OK
    assert report.mapped == ("D1",)


def test_monitor_ignores_all_done_plans(tmp_path):
    plan = _plan(
        now="", tasks=(Task("T1", status="done", done_when="D1",
                            evidence=("ev",)),),
    )
    store, saved = _seed(tmp_path, plan)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    report = monitor.observe(saved)
    assert report.level == LEVEL_OK
    assert report.unmapped_streak == 0


def test_monitor_terminal_check_blocks_done_task_with_unapproved_mapping(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    monitor.initialize(saved, overwrite=True)
    bad = replace(
        saved, now="",
        tasks=(Task("T1", status="done", done_when="D9",
                    evidence=("ev",)),),
    )
    report = monitor.observe(bad)
    assert report.level == LEVEL_REVISE
    assert "终态检查" in report.reason


def test_driver_runs_terminal_drift_check_before_idle(tmp_path):
    plan = _plan(
        now="", tasks=(Task("T1", status="done", done_when="D1",
                            evidence=("ev",)),),
    )
    store, _saved = _seed(tmp_path, plan)

    class BlockingTerminalDrift:
        def observe(self, plan):
            return DriftReport(LEVEL_REVISE, reason="terminal blocked")

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        drift_monitor=BlockingTerminalDrift(),
    )
    record = driver.run_step()
    assert record.status == "revise_required"
    assert record.reason == "terminal blocked"


def test_approved_done_when_sync_does_not_accept_later_manual_edit(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    monitor.initialize(saved, overwrite=True)
    approved = store.save(
        replace(saved, done_when=("D1", "D2", "D3")),
        actor="human", approval="user-ok",
    )
    monitor.observe(approved)
    manual = replace(approved, done_when=("D1", "D2", "D3", "D4"))
    monitor.observe(manual)
    state = monitor.load_state()
    assert state.approved_done_when == ("D1", "D2", "D3")
    assert state.approved_done_when_revision == approved.revision


def test_monitor_warns_when_approved_done_when_changes_from_baseline(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    monitor.initialize(saved, overwrite=True)
    changed = store.save(
        replace(saved, done_when=("D1", "D2", "D3")),
        actor="human", approval="user-ok",
    )
    report = monitor.observe(changed)
    assert report.level == LEVEL_WARN
    assert "基线" in report.reason
    assert monitor.observe(changed).level == LEVEL_OK


def test_monitor_three_unmapped_steps_survive_restart_and_revise(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    monitor.initialize(saved, overwrite=True)
    # Simulate a legacy/manually-edited plan whose NOW no longer maps.
    unmapped = replace(saved, done_when=("D2",))
    assert monitor.observe(unmapped).level == LEVEL_WARN
    assert monitor.observe(unmapped).level == LEVEL_WARN
    blocked = monitor.observe(unmapped)
    assert blocked.level == LEVEL_REVISE
    assert blocked.unmapped_streak == 3

    restarted = GoalDriftMonitor(tmp_path, store=store)
    assert restarted.observe(unmapped).level == LEVEL_REVISE

    state = monitor.record_revise("改为只做 D2", saved.revision, plan=saved)
    assert state.status == "active"
    assert state.unmapped_streak == 0
    assert state.revise_history[0]["reason"].startswith("REVISE:")
    assert monitor.observe(saved).level == LEVEL_OK


def test_done_when_changes_after_revise_require_human(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    monitor.initialize(saved, overwrite=True)
    monitor.record_revise("范围调整", saved.revision, plan=saved)
    second = store.save(
        replace(saved, done_when=("D1", "D2", "D3")),
        actor="human", approval="user-ok",
    )
    assert monitor.observe(second).level != LEVEL_HUMAN
    third = store.save(
        replace(second, done_when=("D1", "D2", "D3", "D4")),
        actor="human", approval="user-ok",
    )
    blocked = monitor.observe(third)
    assert blocked.level == LEVEL_HUMAN
    assert blocked.done_when_changes_after_revise == 2

    reset = monitor.reset_human("人工重新立项", third)
    assert reset.status == "active"
    assert reset.baseline_done_when == third.done_when
    assert reset.revise_history == []
    assert monitor.observe(third).level == LEVEL_OK


def test_unmapped_tasks_checks_approved_set(tmp_path):
    store, saved = _seed(tmp_path)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    unmapped = monitor.unmapped_tasks(
        saved,
        (Task("T2", done_when="D2"), Task("T3", done_when="D9")),
    )
    assert unmapped == ("T3",)


def test_driver_normal_multi_criteria_does_not_warn(tmp_path):
    store, saved = _seed(tmp_path)
    executed = []

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: executed.append(request.task.id) or StepOutcome(
            ok=True, evidence=("ev",)),
    )
    record = driver.run_step()
    assert record.status == "ok"
    assert executed == ["T1"]
    assert not any(event.kind == "drift.warn" for event in store.events())


@pytest.mark.parametrize("level,status,event_kind", [
    (LEVEL_REVISE, "revise_required", "drift.revise_required"),
    (LEVEL_HUMAN, "human_reproject_required", "drift.human_required"),
])
def test_driver_blocks_before_executor_on_drift(
        tmp_path, level, status, event_kind):
    store, _saved = _seed(tmp_path)
    executed = []

    class BlockingDrift:
        def observe(self, plan):
            return DriftReport(level, reason="blocked")

    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: executed.append(request.task.id) or StepOutcome(
            ok=True, evidence=("ev",)),
        drift_monitor=BlockingDrift(),
    )
    record = driver.run_step()
    assert record.status == status
    assert executed == []
    assert any(event.kind == event_kind for event in store.events())


def test_driver_replan_blocks_unmapped_criterion(tmp_path):
    plan = _plan(
        now="", done_when=("D1",),
        tasks=(Task("T1", status="done", done_when="D1",
                    evidence=("ev",)),),
    )
    store, saved = _seed(tmp_path, plan)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
        short_planner=lambda request: ShortPlan(
            tasks=(Task("T2", status="pending", done_when="D9"),),
            now="T2",
        ),
    )
    outcome = driver.replan(reason="test")
    assert outcome.status == "revise_required"
    assert store.load() == saved
    assert any(event.kind == "drift.proposal_unmapped"
               for event in store.events())


def test_driver_submit_revise_requires_approval_for_goal_change(tmp_path):
    store, _saved = _seed(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    with pytest.raises(ApprovalRequired):
        driver.submit_revise("改目标", goal="新目标")
    assert driver.drift.load_state().revise_history == []

    saved = driver.submit_revise(
        "改目标", goal="新目标", approval="user-approved")
    assert saved.goal == "新目标"
    state = driver.drift.load_state()
    assert state is not None and len(state.revise_history) == 1
    assert any(event.kind == "drift.revise" for event in store.events())


def test_human_cli_records_drift_revise(tmp_path, capsys):
    from t15_human import main as human_main

    store, _saved = _seed(tmp_path)
    code = human_main([
        "drift-revise", "--root", str(tmp_path),
        "--reason", "确认只做当前范围",
    ])
    assert code == 0
    state = GoalDriftMonitor(tmp_path, store=store).load_state()
    assert state is not None
    assert state.revise_history[0]["reason"].startswith("REVISE:")
    assert "drift revise recorded" in capsys.readouterr().out


def test_driver_reproject_clears_human_block(tmp_path):
    store, _saved = _seed(tmp_path)
    driver = T15Driver(
        tmp_path, store, GateManifest(gates=()),
        lambda request: StepOutcome(ok=True, evidence=("ev",)),
    )
    driver.drift.initialize(store.load(), overwrite=True)
    driver.submit_revise("调整一", done_when=("D1", "D2", "D3"),
                         approval="a")
    driver.submit_revise("调整二", done_when=("D1", "D2", "D3", "D4"),
                         approval="b")
    assert driver.run_step().status == "human_reproject_required"
    with pytest.raises(Exception, match="human_reproject_required"):
        driver.submit_revise("继续改", goal="新目标")
    plan = driver.reproject("人工重新立项")
    assert plan.revision == store.load().revision
    assert driver.run_step().status == "ok"
    assert driver.drift.load_state().status == "active"


def test_accepted_run_initial_snapshots_map_now(tmp_path):
    from pathlib import Path

    from plan_state import parse_plan

    repo = Path(__file__).resolve().parent.parent
    for run in ("a", "b", "c"):
        snapshot = (repo / "acceptance" / "runs" / run
                    / "plan.history" / "plan-r0001.md")
        plan = parse_plan(snapshot.read_text(encoding="utf-8"))
        run_root = tmp_path / run
        monitor = GoalDriftMonitor(
            run_root, store=PlanStore(run_root))
        monitor.initialize(plan, overwrite=True)
        report = monitor.observe(plan)
        assert report.mapped, (run, report)
        assert report.level == LEVEL_OK, (run, report)


def test_monitor_uses_single_active_task_when_now_empty(tmp_path):
    plan = _plan(
        now="",
        tasks=(
            Task("T1", status="active", done_when="D1"),
            Task("T2", status="pending", hard_deps=("T1",), done_when="D2"),
        ),
    )
    store, saved = _seed(tmp_path, plan)
    monitor = GoalDriftMonitor(tmp_path, store=store)
    report = monitor.observe(saved)
    assert report.level == LEVEL_OK
    assert report.mapped == ("D1",)
