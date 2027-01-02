"""O1 plan.md state: validation, atomic writes, revision, events, approval."""
from __future__ import annotations

from dataclasses import replace

import pytest

from plan_state import (
    ApprovalRequired,
    Plan,
    PlanStore,
    PlanValidationError,
    Task,
    parse_plan,
    project_window,
    render_plan,
    validate_plan,
)


def _tasks() -> tuple[Task, ...]:
    return (
        Task("T1", title="入口校验", status="active",
             done_when="D1", verify="pytest -q"),
        Task("T2", title="补负数测试", status="pending",
             hard_deps=("T6",), done_when="D2", verify="pytest -q",
             evidence=("tests/test_a.py",)),
        Task("T3", title="修边界", status="blocked", done_when="D2"),
        Task("T4", title="文档", status="parked", done_when="D2"),
        Task("T5", title="无关任务", status="pending", done_when="D1"),
        Task("T6", title="依赖任务", status="done", done_when="D1",
             verify="pytest -q", evidence=("out/evidence.txt",)),
    )


def _plan(**over) -> Plan:
    data = dict(
        plan_id="P1", goal="把 add 改对",
        done_when=("D1", "D2"),
        constraints=("system 字节不变",),
        budget={"rounds": 5, "tokens": 8000},
        big_step="S1", now="T1", next=("T2",),
        blocked=("T3",), parked=("T4",), tasks=_tasks(),
    )
    data.update(over)
    return Plan(**data)


def test_save_load_roundtrip_revision_and_table(tmp_path):
    store = PlanStore(tmp_path)
    saved = store.save(_plan(), actor="planner", note="initial")
    assert saved.revision == 1
    assert store.load() == saved
    text = (tmp_path / "plan.md").read_text(encoding="utf-8")
    assert "state_version: plan-v1" in text
    assert "| id | status |" in text and "T6" in text
    assert store.events()[0].kind == "plan.created"
    assert store.events()[0].revision == 1
    second = store.save(_plan(budget={"rounds": 4}), actor="planner")
    assert second.revision == 2
    assert [event.kind for event in store.events()] == [
        "plan.created", "plan.updated"]
    assert "budget" in store.events()[1].data["changed"]
    assert store.snapshot_path(1).is_file()
    assert store.snapshot_path(1).read_text(encoding="utf-8") == render_plan(saved)


def test_goal_change_requires_approval(tmp_path):
    store = PlanStore(tmp_path)
    store.save(_plan(), actor="planner")
    with pytest.raises(ApprovalRequired, match="goal"):
        store.save(_plan(goal="新目标"), actor="planner")
    assert store.load().revision == 1
    approved = store.save(
        _plan(goal="新目标"), actor="user", approval="user:2026-12-20")
    assert approved.revision == 2
    assert store.load().goal == "新目标"
    event = store.events()[-1]
    assert event.data["approval"] == "user:2026-12-20"
    with pytest.raises(ApprovalRequired, match="done_when"):
        store.save(_plan(goal="新目标", done_when=("D1", "D2", "D3")),
                   actor="planner")


def test_protected_constraints_also_need_approval(tmp_path):
    store = PlanStore(tmp_path)
    store.save(_plan(), actor="planner")
    with pytest.raises(ApprovalRequired, match="constraints"):
        store.save(_plan(constraints=()), actor="planner")


@pytest.mark.parametrize("over,match", [
    ({"now": "T9"}, "不存在"),
    ({"next": ("T2", "T5", "T6")}, "最多 2"),
    ({"blocked": ("T9",)}, "不存在"),
])
def test_invalid_plan_rejected(over, match):
    with pytest.raises(PlanValidationError, match=match):
        validate_plan(_plan(**over))


def test_now_mapping_and_done_evidence_are_validated():
    bad_task = Task("T1", status="done", done_when="D1")
    with pytest.raises(PlanValidationError, match="evidence"):
        validate_plan(_plan(tasks=(bad_task,)))
    tasks = list(_tasks())
    tasks[0] = Task("T1", status="active", done_when="")
    bad_now = _plan(now="T1", tasks=tuple(tasks))
    with pytest.raises(PlanValidationError, match="done_when"):
        validate_plan(bad_now)


def test_projection_keeps_now_next_blocked_and_dependencies_only():
    plan = _plan(next=("T2",))
    window = project_window(plan)
    ids = [item["id"] for item in window["tasks"]]
    assert "T1" in ids and "T2" in ids and "T3" in ids and "T4" in ids
    assert "T6" in ids  # dependency of T2
    assert "T5" not in ids
    assert window["window_task_ids"] == ids
    assert window["next"] == ["T2"]


def test_failed_replace_leaves_old_plan_and_no_temp(tmp_path, monkeypatch):
    store = PlanStore(tmp_path)
    store.save(_plan(), actor="planner")
    old = store.load()

    def boom(src, dst):
        raise OSError("simulated crash")

    monkeypatch.setattr("plan_state.os.replace", boom)
    with pytest.raises(OSError, match="simulated crash"):
        store.save(_plan(goal="不应落盘"), actor="planner",
                   approval="user")
    assert store.load() == old
    assert not list(tmp_path.glob("plan.md.tmp.*"))
