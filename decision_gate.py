"""DecisionGate v1：长程 T15 的决策批处理协议核心。

这里只定义记录结构、依据重算、触发优先级和返工三层；不实现 planner/driver，
也不调用模型。阈值是调用方配置，不是协议常量。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Mapping

from irreversible import is_irreversible_decision

PROTOCOL_VERSION = "decision-gate-v1"

BASIS_KINDS = ("requirement", "code", "test", "decision", "artifact", "user")
BASIS_STATUSES = ("intact", "weakened", "invalidated", "unknown")
DECISION_STATUSES = ("tentative", "confirmed", "overridden", "stale")
IMPACTS = ("low", "medium", "high")
REVERSIBILITY = ("local", "module", "irreversible")
MODES = ("batchable", "blocking", "assumption")
OPEN_STATUSES = ("tentative", "stale")
REWORK_LEVELS = ("small", "medium", "large")


@dataclass(frozen=True)
class BasisRef:
    """一个可重算的依据；纯文字理由放 confidence_summary，不放这里。"""

    kind: str
    ref: str
    snapshot: str = ""
    checkable: bool = True

    def __post_init__(self) -> None:
        if self.kind not in BASIS_KINDS:
            raise ValueError(f"unknown basis kind: {self.kind!r}")
        if not self.ref:
            raise ValueError("basis ref must be non-empty")


@dataclass(frozen=True)
class Option:
    id: str
    summary: str
    pros: tuple[str, ...] = ()
    cons: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReworkEstimate:
    """改选后的固定三层返工预估；具体明细由 assumes 依赖图推导。"""

    unaffected: tuple[str, ...] = ()
    affected: tuple[str, ...] = ()
    scope: str = "small"
    reason: str = ""

    def __post_init__(self) -> None:
        if self.scope not in REWORK_LEVELS:
            raise ValueError(f"unknown rework scope: {self.scope!r}")


@dataclass(frozen=True)
class DecisionRecord:
    id: str
    title: str
    question: str
    options: tuple[Option, ...]
    recommendation: str
    confidence: str = "medium"
    confidence_basis: tuple[BasisRef, ...] = ()
    confidence_summary: str = ""
    basis_status: str = "unknown"
    impact: str = "medium"
    reversibility: str = "local"
    affected: tuple[str, ...] = ()
    assumption: str = ""
    status: str = "tentative"
    mode: str = "batchable"
    batch_id: str = ""
    review_by: str = ""
    rework: dict[str, ReworkEstimate] = field(default_factory=dict)
    resolution_source: str = ""

    def __post_init__(self) -> None:
        if not self.id or not self.title or not self.question:
            raise ValueError("decision id/title/question are required")
        if len(self.options) < 2:
            raise ValueError("decision needs at least two options")
        option_ids = {option.id for option in self.options}
        if len(option_ids) != len(self.options):
            raise ValueError("option ids must be unique")
        if self.recommendation not in option_ids:
            raise ValueError("recommendation must name an option")
        if self.confidence not in ("low", "medium", "high"):
            raise ValueError("confidence must be low/medium/high")
        if self.basis_status not in BASIS_STATUSES:
            raise ValueError(f"unknown basis status: {self.basis_status!r}")
        if self.impact not in IMPACTS:
            raise ValueError(f"unknown impact: {self.impact!r}")
        if self.reversibility not in REVERSIBILITY:
            raise ValueError(f"unknown reversibility: {self.reversibility!r}")
        if self.status not in DECISION_STATUSES:
            raise ValueError(f"unknown status: {self.status!r}")
        if self.mode not in MODES:
            raise ValueError(f"unknown mode: {self.mode!r}")
        if set(self.rework) - option_ids:
            raise ValueError("rework keys must be option ids")

    @property
    def critical(self) -> bool:
        return (
            self.mode == "blocking"
            or self.impact == "high"
            or is_irreversible_decision(self)
            or self.basis_status == "invalidated"
            or self.status == "stale"
        )


@dataclass(frozen=True)
class ReviewTrigger:
    kind: str                 # critical | batch | progress | none
    reason: str
    decision_ids: tuple[str, ...] = ()
    pending_not_due: tuple[str, ...] = ()


@dataclass(frozen=True)
class DecisionReviewPackage:
    trigger: ReviewTrigger
    decisions: tuple[DecisionRecord, ...]


class DecisionQueue:
    """In-memory open/batched decisions for one T15 run."""

    def __init__(self, decisions: tuple[DecisionRecord, ...] = (),
                 *, batch_size: int = 3) -> None:
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        self.batch_size = batch_size
        self._records: dict[str, DecisionRecord] = {}
        for decision in decisions:
            self.add(decision)

    def add(self, decision: DecisionRecord) -> None:
        if decision.id in self._records:
            raise ValueError(f"decision id 重复：{decision.id}")
        self._records[decision.id] = decision

    def set_basis_status(self, decision_id: str, status: str) -> DecisionRecord:
        if decision_id not in self._records:
            raise KeyError(decision_id)
        if status not in BASIS_STATUSES:
            raise ValueError(f"unknown basis status: {status!r}")
        decision = self._records[decision_id]
        if decision.basis_status == status:
            return decision
        updated = replace(decision, basis_status=status)
        self._records[decision_id] = updated
        return updated

    @property
    def records(self) -> tuple[DecisionRecord, ...]:
        return tuple(self._records.values())

    def open_records(self) -> tuple[DecisionRecord, ...]:
        return tuple(
            record for record in self._records.values()
            if record.status in OPEN_STATUSES)

    def trigger(self, **kwargs):
        return review_trigger(
            self.records, batch_size=self.batch_size, **kwargs)

    def package(self, trigger: ReviewTrigger | None = None,
                **kwargs) -> DecisionReviewPackage:
        trigger = trigger or self.trigger(**kwargs)
        return DecisionReviewPackage(
            trigger=trigger,
            decisions=tuple(
                self._records[decision_id]
                for decision_id in trigger.decision_ids
                if decision_id in self._records
            ),
        )

    def reopen_assumed(self, decision_id: str) -> DecisionRecord:
        if decision_id not in self._records:
            raise KeyError(decision_id)
        decision = self._records[decision_id]
        if decision.status != "confirmed" or decision.resolution_source != "assume":
            raise ValueError(f"decision 不是可回填的 ASSUME：{decision_id}")
        updated = replace(
            decision, status="tentative", resolution_source="")
        self._records[decision_id] = updated
        return updated

    def resolve(self, decision_id: str, choice: str,
                *, source: str = "user") -> DecisionRecord:
        if decision_id not in self._records:
            raise KeyError(decision_id)
        decision = self._records[decision_id]
        if decision.status not in OPEN_STATUSES:
            raise ValueError(f"decision 已关闭：{decision_id}")
        if choice not in {option.id for option in decision.options}:
            raise ValueError(f"未知 option：{choice}")
        status = "confirmed" if choice == decision.recommendation else "overridden"
        updated = replace(
            decision, status=status, resolution_source=source)
        self._records[decision_id] = updated
        return updated

    def resolve_answers(self, answers: Mapping[str, str]) -> tuple[DecisionRecord, ...]:
        resolved = []
        for record in self.open_records():
            if record.id in answers:
                resolved.append(self.resolve(record.id, answers[record.id]))
        return tuple(resolved)

    def to_dict(self) -> list[dict]:
        return [_record_to_dict(record) for record in self.records]

    @classmethod
    def from_dict(cls, raw: list[dict],
                  *, batch_size: int = 3) -> "DecisionQueue":
        if not isinstance(raw, list):
            raise ValueError("decision queue must be a list")
        return cls(tuple(_record_from_dict(item) for item in raw),
                   batch_size=batch_size)


def _record_to_dict(record: DecisionRecord) -> dict:
    return asdict(record)


def _record_from_dict(raw: Mapping) -> DecisionRecord:
    if not isinstance(raw, Mapping):
        raise ValueError("decision record must be an object")
    return DecisionRecord(
        id=raw["id"],
        title=raw["title"],
        question=raw["question"],
        options=tuple(
            Option(
                id=item["id"], summary=item["summary"],
                pros=tuple(item.get("pros") or ()),
                cons=tuple(item.get("cons") or ()),
            )
            for item in raw["options"]
        ),
        recommendation=raw["recommendation"],
        confidence=raw.get("confidence", "medium"),
        confidence_basis=tuple(
            BasisRef(
                kind=item["kind"], ref=item["ref"],
                snapshot=item.get("snapshot", ""),
                checkable=bool(item.get("checkable", True)),
            )
            for item in (raw.get("confidence_basis") or ())
        ),
        confidence_summary=raw.get("confidence_summary", ""),
        basis_status=raw.get("basis_status", "unknown"),
        impact=raw.get("impact", "medium"),
        reversibility=raw.get("reversibility", "local"),
        affected=tuple(raw.get("affected") or ()),
        assumption=raw.get("assumption", ""),
        status=raw.get("status", "tentative"),
        mode=raw.get("mode", "batchable"),
        batch_id=raw.get("batch_id", ""),
        review_by=raw.get("review_by", ""),
        resolution_source=raw.get("resolution_source", ""),
        rework={
            key: ReworkEstimate(
                unaffected=tuple(value.get("unaffected") or ()),
                affected=tuple(value.get("affected") or ()),
                scope=value.get("scope", "small"),
                reason=value.get("reason", ""),
            )
            for key, value in (raw.get("rework") or {}).items()
        },
    )


def decision_from_dict(raw: Mapping) -> DecisionRecord:
    """Public parser for planner/executor produced DecisionRecord objects."""
    return _record_from_dict(raw)


def decision_content_key(record: DecisionRecord) -> tuple:
    """Conflict key for a repeated decision id (ignores lifecycle fields)."""
    return (
        record.id,
        record.title,
        record.question,
        record.options,
        record.recommendation,
        record.confidence,
        record.confidence_basis,
        record.confidence_summary,
        record.impact,
        record.reversibility,
        record.affected,
        record.assumption,
        record.mode,
        record.rework,
    )


def compute_basis_status(
    basis: tuple[BasisRef, ...],
    observations: dict[str, str],
) -> str:
    """把当前观察折叠成 intact/weakened/invalidated/unknown。

    observations 以 BasisRef.ref 为键，值是同样的四种状态；无法机器检查的
    basis 一律 unknown，避免把文字理由伪装成可自动验证。
    """
    statuses: list[str] = []
    for ref in basis:
        if not ref.checkable:
            statuses.append("unknown")
            continue
        value = observations.get(ref.ref, "unknown")
        if value not in BASIS_STATUSES:
            value = "unknown"
        statuses.append(value)
    if "invalidated" in statuses:
        return "invalidated"
    if "weakened" in statuses:
        return "weakened"
    if statuses and all(status == "intact" for status in statuses):
        return "intact"
    return "unknown"


def review_trigger(
    decisions: tuple[DecisionRecord, ...] | list[DecisionRecord],
    *,
    batch_size: int = 3,
    steps: int = 0,
    step_limit: int | None = None,
    artifacts: int = 0,
    artifact_limit: int | None = None,
    budget_exhausted: bool = False,
    milestone_done: bool = False,
) -> ReviewTrigger:
    """按 critical > batch > progress 的优先级判断是否需要验收。

    progress 触发不消费未到批量的决策；它只报进度，pending_not_due 里列出
    仍未到期的决策 id。
    """
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    open_decisions = [d for d in decisions if d.status in OPEN_STATUSES]
    critical = [d for d in open_decisions if d.critical]
    if critical:
        return ReviewTrigger(
            "critical",
            f"critical: {', '.join(d.id for d in critical)}",
            tuple(d.id for d in open_decisions),
        )
    if len(open_decisions) >= batch_size:
        return ReviewTrigger(
            "batch",
            f"open decisions {len(open_decisions)} >= {batch_size}",
            tuple(d.id for d in open_decisions),
        )
    progress_reasons: list[str] = []
    if step_limit is not None and steps >= step_limit:
        progress_reasons.append(f"steps {steps} >= {step_limit}")
    if artifact_limit is not None and artifacts >= artifact_limit:
        progress_reasons.append(f"artifacts {artifacts} >= {artifact_limit}")
    if budget_exhausted:
        progress_reasons.append("budget exhausted")
    if milestone_done:
        progress_reasons.append("milestone done")
    if progress_reasons:
        return ReviewTrigger(
            "progress",
            "; ".join(progress_reasons),
            (),
            tuple(d.id for d in open_decisions),
        )
    return ReviewTrigger("none", "", (), tuple(d.id for d in open_decisions))
