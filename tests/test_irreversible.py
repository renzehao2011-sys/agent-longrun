from decision_gate import DecisionRecord, Option
from hitl import OperationRequest
from irreversible import (
    collect_irreversible_signals,
    irreversible_decision_signals,
    irreversible_operation_signal,
    is_irreversible_decision,
    operation_irreversible_reason,
)


def _decision(reversibility="irreversible"):
    return DecisionRecord(
        id="D1", title="路径", question="选哪条？",
        options=(Option("A", "A"), Option("B", "B")),
        recommendation="A", reversibility=reversibility,
    )


def test_decision_and_operation_share_irreversible_signals():
    record = _decision()
    assert is_irreversible_decision(record) is True
    signals = irreversible_decision_signals([record])
    assert len(signals) == 1
    assert signals[0].source == "decision"
    assert signals[0].id == "D1"
    assert signals[0].required_authority == "human_or_independent_review"

    operation = OperationRequest(
        "file.write", {"path": "src/a.py"},
        side_effect="local", reversible=False)
    assert operation_irreversible_reason(operation)
    signal = irreversible_operation_signal(operation)
    assert signal is not None and signal.source == "operation"
    assert "src/a.py" in signal.id

    all_signals = collect_irreversible_signals(
        [record], [operation])
    assert {item.source for item in all_signals} == {
        "decision", "operation"}


def test_reversible_operations_are_not_irreversible():
    write = OperationRequest(
        "file.write", {"path": "src/a.py"},
        side_effect="local", reversible=True)
    read = OperationRequest(
        "file.observe", {"path": "src/a.py"},
        side_effect="none")
    assert operation_irreversible_reason(write) == ""
    assert operation_irreversible_reason(read) == ""
    assert irreversible_operation_signal(write) is None
    external = OperationRequest(
        "file.write", {"path": "src/a.py"},
        side_effect="external", reversible=True)
    assert "hard redline" in operation_irreversible_reason(external)
    local_decision = _decision("local")
    assert is_irreversible_decision(local_decision) is False
    assert irreversible_decision_signals([local_decision]) == ()
