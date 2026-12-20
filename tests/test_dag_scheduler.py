"""O2: DAG cycle checks, evidence-based readiness, model-proposed reorders."""
from __future__ import annotations

from dataclasses import replace

import pytest

from dag_scheduler import (
    DagCycleError,
    ReplanGate,
    ReplanProposal,
    ReplanRejected,
    SoftDepChange,
    apply_replan,
    readiness,
    validate_dag,
)
from plan_state import Plan, PlanStore, Task


def _tasks() -> tuple[Task, ...]:
    return (
        Task("T1", status="active", done_when="D1"),
        Task("T2", status="pending", hard_deps=("T6",), done_when="D2"),
        Task("T3", status="pending", hard_deps=("T1",), done_when="D1"),
        Task("T4", status="pending", done_when="D2"),
        Task("T5", status="pending", hard_deps=("T2",), done_when="D2"),
        Task("T6", status="done", done_when="D1", evidence=("out.txt",)),
    )


def _plan(**over) -> Plan:
    data = dict(
        plan_id="P1", goal="目标", done_when=("D1", "D2"),
        constraints=(), budget={"rounds": 3}, big_step="S1",
        now="T1", next=("T2",), blocked=(), parked=(), tasks=_tasks(),
    )
    data.update(over)
    return Plan(**data)


def test_readiness_uses_evidence_for_hard_deps_and_prefers_next():
    result = readiness(_plan())
    assert result.ready == ("T2", "T4")
    assert result.waiting["T3"] == ("T1",)
    assert result.waiting["T5"] == ("T2",)

    none_done = readiness(_plan(), evidence_ok=lambda task: False)
    assert "T2" not in none_done.ready
    assert none_done.waiting["T2"] == ("T6",)
    assert none_done.ready == ("T4",)


def test_soft_deps_sort_without_blocking():
    tasks = (
        Task("A", status="pending", soft_deps=("B",), done_when="D1"),
        Task("B", status="pending", done_when="D1"),
    )
    plan = _plan(tasks=tasks, now="", next=(), blocked=(), parked=())
    result = readiness(plan)
    assert result.ready == ("B", "A")


def test_dag_rejects_cycle_in_hard_and_soft_edges():
    tasks = list(_tasks())
    tasks[3] = Task("T4", status="pending", soft_deps=("T2",),
                    done_when="D2")
    tasks[1] = Task("T2", status="pending", hard_deps=("T6",),
                    soft_deps=("T4",), done_when="D2")
    with pytest.raises(DagCycleError):
        validate_dag(_plan(tasks=tuple(tasks)))


def test_replan_requires_reason_evidence_and_accepts_soft_changes():
    plan = _plan(now="", next=(), blocked=(), parked=())
    gate = ReplanGate(min_interval=1)
    no_reason = ReplanProposal("model", "", ("diff:1",))
    with pytest.raises(ReplanRejected, match="reason"):
        apply_replan(plan, no_reason, step=1, gate=gate)
    no_evidence = ReplanProposal("model", "调整顺序", ())
    with pytest.raises(ReplanRejected, match="evidence"):
        apply_replan(plan, no_evidence, step=1, gate=gate)

    proposal = ReplanProposal(
        "model", "T4 在 T2 之后更合适", ("diff:1",),
        next=("T4",), soft_changes=(SoftDepChange("T4", add=("T2",)),),
    )
    updated = apply_replan(plan, proposal, step=2, gate=gate)
    assert updated.next == ("T4",)
    assert "T2" in updated.tasks[3].soft_deps
    assert gate.last_step == 2


def test_replan_rejects_unready_next_and_cycles():
    plan = _plan(now="", next=(), blocked=(), parked=())
    gate = ReplanGate()
    with pytest.raises(ReplanRejected, match="前驱未满足"):
        apply_replan(
            plan,
            ReplanProposal("model", "跳步", ("diff:1",), next=("T5",)),
            step=1, gate=gate,
        )

    tasks = list(_tasks())
    tasks[1] = Task("T2", status="pending", hard_deps=("T6",),
                    soft_deps=("T4",), done_when="D2")
    tasks[3] = Task("T4", status="pending", soft_deps=("T2",),
                    done_when="D2")
    cycle_plan = _plan(now="", next=(), blocked=(), parked=(),
                       tasks=tuple(tasks))
    with pytest.raises(DagCycleError):
        apply_replan(
            cycle_plan,
            ReplanProposal("model", "加软依赖", ("diff:1",),
                           soft_changes=(SoftDepChange("T2", add=("T4",)),)),
            step=1, gate=gate,
        )


def test_replan_gate_debounces_and_requires_new_evidence():
    plan = _plan(now="", next=(), blocked=(), parked=())
    gate = ReplanGate(min_interval=2)
    first = ReplanProposal("model", "先排 T4", ("e1",), next=("T4",))
    apply_replan(plan, first, step=5, gate=gate)
    with pytest.raises(ReplanRejected, match="太频繁"):
        apply_replan(
            plan, ReplanProposal("model", "又换", ("e2",), next=("T2",)),
            step=6, gate=gate,
        )

    gate.last_step = 3  # allow checking the evidence rule separately
    with pytest.raises(ReplanRejected, match="新 evidence"):
        apply_replan(
            plan, ReplanProposal("model", "同证据", ("e1",), next=("T2",)),
            step=5, gate=gate,
        )
    updated = apply_replan(
        plan, ReplanProposal("model", "新证据", ("e3",), next=("T2",)),
        step=5, gate=gate,
    )
    assert updated.next == ("T2",)


def test_replan_with_store_writes_structured_event(tmp_path):
    store = PlanStore(tmp_path)
    saved = store.save(_plan(now="", next=(), blocked=(), parked=()),
                       actor="seed")
    gate = ReplanGate()
    updated = apply_replan(
        saved,
        ReplanProposal("model", "补软依赖", ("diff:abc",),
                       next=("T4",),
                       soft_changes=(SoftDepChange("T4", add=("T2",)),)),
        step=7, gate=gate, store=store,
    )
    assert updated.revision == 2 and updated.next == ("T4",)
    events = store.events()
    assert [event.kind for event in events] == [
        "plan.created", "plan.updated", "replan.applied"]
    event = events[-1]
    assert event.actor == "model"
    assert event.data["step"] == 7
    assert event.data["reason"] == "补软依赖"
    assert event.data["evidence"] == ["diff:abc"]
