"""Shared irreversible-source classification for decisions and operations.

Decision-level and operation-level sources have different trigger chains:
open ``irreversible`` DecisionRecords drive the O3 irreversible gate/O4/human
stop; irreversible OperationRequests are blocked by pre-execution HITL.
Both consume the same classifiers/signal type here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

READ_ONLY_KINDS = frozenset(
    ("observe", "read", "file.observe", "file.read"))


@dataclass(frozen=True)
class IrreversibleSignal:
    source: str                 # decision | operation
    id: str
    reason: str
    required_authority: str = "human_or_independent_review"

    def to_dict(self) -> dict[str, str]:
        return {
            "source": self.source,
            "id": self.id,
            "reason": self.reason,
            "required_authority": self.required_authority,
        }


def is_irreversible_decision(record: Any) -> bool:
    return getattr(record, "reversibility", "") == "irreversible"


def irreversible_decision_signals(
        decisions: Iterable[Any]) -> tuple[IrreversibleSignal, ...]:
    return tuple(
        IrreversibleSignal(
            source="decision", id=str(getattr(record, "id", "")),
            reason=(
                f"DecisionRecord {getattr(record, 'id', '')} "
                "declares reversibility=irreversible"),
        )
        for record in decisions
        if is_irreversible_decision(record)
    )


def operation_irreversible_reason(
        operation: Any, *,
        read_kinds: Iterable[str] = READ_ONLY_KINDS) -> str:
    side_effect = getattr(operation, "side_effect", "unknown")
    if side_effect in ("external", "unknown"):
        return f"side effect {side_effect!r} is a hard redline"
    kind = getattr(operation, "kind", "")
    if kind not in set(read_kinds) and getattr(
            operation, "reversible", False) is not True:
        return "operation must be local and reversible"
    return ""


def is_irreversible_operation(operation: Any) -> bool:
    return bool(operation_irreversible_reason(operation))


def irreversible_operation_signal(
        operation: Any) -> IrreversibleSignal | None:
    reason = operation_irreversible_reason(operation)
    if not reason:
        return None
    kind = str(getattr(operation, "kind", "operation"))
    params = getattr(operation, "params", {}) or {}
    target = params.get("path") or params.get("command") or ""
    id_value = f"{kind}:{target}" if target else kind
    return IrreversibleSignal(
        source="operation", id=id_value, reason=reason)


def collect_irreversible_signals(
        decisions: Iterable[Any] = (),
        operations: Iterable[Any] = (),
) -> tuple[IrreversibleSignal, ...]:
    return (
        *irreversible_decision_signals(decisions),
        *(signal for operation in operations
          if (signal := irreversible_operation_signal(operation)) is not None),
    )
