"""DecisionGate v1：依据重算、触发优先级与三层返工。"""
from __future__ import annotations

import json

import pytest

from decision_gate import (
    BasisRef,
    DecisionQueue,
    DecisionRecord,
    Option,
    ReworkEstimate,
    compute_basis_status,
    review_trigger,
)


def _d(id: str = "D1", **over) -> DecisionRecord:
    data = dict(
        id=id,
        title="是否先校验输入",
        question="入口先校验还是先计算？",
        options=(
            Option("A", "先校验", ("错误更早暴露",), ("多一次检查",)),
            Option("B", "先计算", ("少一次检查",), ("非法输入进入计算",)),
        ),
        recommendation="A",
        confidence="medium",
        confidence_basis=(
            BasisRef("requirement", "REQUIREMENTS.md#A1"),
            BasisRef("code", "src/a.py#add", "sha256:abc"),
        ),
        basis_status="intact",
        impact="medium",
        reversibility="local",
        assumption="按先校验继续",
        rework={"B": ReworkEstimate(
            unaffected=("README.md",),
            affected=("src/a.py", "tests/test_a.py"),
            scope="small",
            reason="只改入口顺序并重跑测试",
        )},
    )
    data.update(over)
    return DecisionRecord(**data)


def test_basis_status_prefers_invalidated_over_weakened():
    refs = (BasisRef("requirement", "REQUIREMENTS.md#A1"),
            BasisRef("test", "tests/test_a.py::test_add"))
    assert compute_basis_status(refs, {
        "REQUIREMENTS.md#A1": "weakened",
        "tests/test_a.py::test_add": "invalidated",
    }) == "invalidated"
    assert compute_basis_status(refs, {
        "REQUIREMENTS.md#A1": "weakened",
        "tests/test_a.py::test_add": "intact",
    }) == "weakened"
    assert compute_basis_status(refs, {
        "REQUIREMENTS.md#A1": "intact",
        "tests/test_a.py::test_add": "intact",
    }) == "intact"
    assert compute_basis_status((BasisRef("user", "chat:1", checkable=False),), {
        "chat:1": "intact",
    }) == "unknown"


def test_trigger_priority_critical_then_batch_then_progress():
    high = _d("D1", impact="high")
    normal = _d("D2")
    critical = review_trigger(
        (high, normal), batch_size=3, steps=9, step_limit=8,
        milestone_done=True)
    assert critical.kind == "critical"
    assert critical.decision_ids == ("D1", "D2")

    batch = review_trigger(
        (_d("D1"), _d("D2"), _d("D3")), batch_size=3,
        steps=9, step_limit=8)
    assert batch.kind == "batch"
    assert batch.decision_ids == ("D1", "D2", "D3")

    progress = review_trigger(
        (_d("D1"), _d("D2")), batch_size=3, steps=9, step_limit=8)
    assert progress.kind == "progress"
    assert progress.decision_ids == ()
    assert progress.pending_not_due == ("D1", "D2")

    none = review_trigger((_d("D1"),), batch_size=3, steps=1, step_limit=8)
    assert none.kind == "none"


def test_invalidated_basis_is_critical_even_at_one_decision():
    d = _d("D1", basis_status="invalidated")
    trigger = review_trigger((d,), batch_size=3)
    assert trigger.kind == "critical"
    assert trigger.decision_ids == ("D1",)


def test_rework_has_three_layers_and_validates_scope():
    rw = _d().rework["B"]
    assert rw.unaffected and rw.affected
    assert rw.scope == "small" and rw.reason
    with pytest.raises(ValueError, match="scope"):
        ReworkEstimate(unaffected=(), affected=(), scope="huge")


def test_confirmed_decisions_are_not_queued():
    confirmed = _d("D1", status="confirmed")
    trigger = review_trigger((confirmed,), batch_size=3, milestone_done=True)
    assert trigger.kind == "progress"
    assert trigger.decision_ids == ()
    assert trigger.pending_not_due == ()


def test_decision_queue_batches_and_resolves():
    queue = DecisionQueue((_d("D1"), _d("D2"), _d("D3")))
    trigger = queue.trigger()
    assert trigger.kind == "batch"
    package = queue.package(trigger)
    assert [d.id for d in package.decisions] == ["D1", "D2", "D3"]
    resolved = queue.resolve_answers({"D1": "A", "D2": "B"})
    assert [(d.id, d.status) for d in resolved] == [
        ("D1", "confirmed"), ("D2", "overridden")]
    # D3 remains open; batch now has one open decision.
    assert [d.id for d in queue.open_records()] == ["D3"]
    assert queue.trigger().kind == "none"
    with pytest.raises(ValueError, match="已关闭"):
        queue.resolve("D1", "A")
    with pytest.raises(ValueError, match="未知 option"):
        queue.resolve("D3", "Z")


def test_decision_queue_priority_and_duplicate_id():
    queue = DecisionQueue((_d("D1", impact="high"), _d("D2")))
    assert queue.trigger().kind == "critical"
    with pytest.raises(ValueError, match="重复"):
        queue.add(_d("D1"))


def test_decision_queue_json_roundtrip_keeps_status_and_rework():
    queue = DecisionQueue((_d("D1"), _d("D2", status="overridden")))
    payload = queue.to_dict()
    json.dumps(payload, ensure_ascii=False)
    restored = DecisionQueue.from_dict(payload)
    assert restored.records == queue.records


def test_resolution_source_is_kept_and_roundtrips():
    queue = DecisionQueue((_d("D1"),))
    resolved = queue.resolve("D1", "A", source="assume")
    assert resolved.resolution_source == "assume"
    restored = DecisionQueue.from_dict(queue.to_dict())
    assert restored.records[0].resolution_source == "assume"
