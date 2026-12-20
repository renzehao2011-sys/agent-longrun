"""Plan rework after a user overrides a decision recommendation."""
from __future__ import annotations

from decision_gate import DecisionRecord, Option, ReworkEstimate
from decision_rework import apply_decision_rework
from plan_state import Plan, Task


def _plan() -> Plan:
    return Plan(
        plan_id="P1", goal="目标", done_when=("D1", "D2", "D3"),
        now="T2", tasks=(
            Task("T1", status="done", done_when="D1", evidence=("old",)),
            Task("T2", status="pending", hard_deps=("T1",), done_when="D2"),
            Task("T3", status="pending", done_when="D3"),
        ),
    )


def _decision() -> DecisionRecord:
    return DecisionRecord(
        id="D1", title="入口方案", question="A 还是 B？",
        options=(Option("A", "A 路径"), Option("B", "B 路径")),
        recommendation="A", affected=("T1", "src/a.py"),
        assumption="按 A",
        rework={"B": ReworkEstimate(
            unaffected=("T3",), affected=("T2", "tests/test_a.py"),
            scope="medium", reason="要退回入口并重跑依赖任务",
        )},
    )


def test_override_reverts_affected_and_downstream_tasks():
    plan = _plan()
    outcome = apply_decision_rework(plan, _decision(), "B")
    assert outcome.affected_tasks == ("T1", "T2")
    assert outcome.affected_files == ("src/a.py", "tests/test_a.py")
    assert outcome.scope == "medium"
    assert outcome.plan.now == "T1"
    assert outcome.plan.tasks[0].status == "pending"
    assert outcome.plan.tasks[0].evidence == ()
    assert outcome.plan.tasks[1].status == "pending"
    assert outcome.plan.tasks[2].status == "pending"
    assert outcome.plan.tasks[2].evidence == ()


def test_recommendation_is_noop_and_unmapped_files_are_reported():
    plan = _plan()
    assert apply_decision_rework(plan, _decision(), "A").plan == plan
    decision = DecisionRecord(
        id="D2", title="别的", question="选？",
        options=(Option("A", "A"), Option("B", "B")),
        recommendation="A", affected=("src/other.py",),
    )
    outcome = apply_decision_rework(plan, decision, "B")
    assert outcome.plan == plan
    assert outcome.affected_tasks == ()
    assert outcome.affected_files == ("src/other.py",)
