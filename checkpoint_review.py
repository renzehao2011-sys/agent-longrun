"""O4 checkpoint review driver: full gate first, then independent review.

The driver runs O3's gate layer, passes the raw gate evidence/root to an
injected independent reviewer, validates the structured ReviewReport from
CHECKPOINT_REVIEW_PROTOCOL.md, and archives it under ``reviews/``.
It does not call an LLM itself; T15 supplies the independent subagent.
"""
from __future__ import annotations

import json
import pathlib
import re
from dataclasses import asdict, dataclass
from typing import Any, Callable, Mapping, Sequence

from gate_adapter import LAYERS, LayerResult, run_layer
from runtime_log import gate_payload, review_payload

REVIEW_PROTOCOL = "checkpoint-review-v1"
VERDICTS = ("PROCEED", "ASK_ME", "REVERT", "NARROW", "BLOCK")
CATEGORIES = (
    "correctness", "requirement", "scope", "test-evidence",
    "claim", "security", "assumption",
)
SEVERITIES = ("blocker", "major", "minor")
ASSUMPTION_STATUSES = ("intact", "weakened", "invalidated", "unknown")


class ReviewValidationError(ValueError):
    """Reviewer output violates the checkpoint review protocol."""


@dataclass(frozen=True)
class ReviewTriggerInput:
    """T15 当前实际接线的 O4 触发节点（marked_done / milestone / key_node_done / irreversible）。

    早期草稿的 commit/merge/changed_goal/changed_deps/consecutive_failures/
    budget_threshold/error_promotion/irreversible 没有对应的 T15 事件或节点，
    已删除，避免保留不可达声明。
    """

    marked_done: bool = False
    milestone_done: bool = False
    key_node_done: bool = False
    irreversible: bool = False


@dataclass(frozen=True)
class ReviewRequest:
    root: pathlib.Path
    node_id: str
    node_kind: str
    plan_revision: int
    layer: str
    trigger: str
    gate: LayerResult
    changed_paths: tuple[str, ...] = ()
    evidence_paths: tuple[str, ...] = ()
    context_paths: tuple[str, ...] = ()
    task_context: str = ""
    review_id: str = ""


@dataclass(frozen=True)
class ReviewOutcome:
    report: Mapping[str, Any]
    request: ReviewRequest
    archive_path: pathlib.Path


def review_triggers(data: ReviewTriggerInput) -> tuple[str, ...]:
    """Return the supported T15 key-node review reasons."""
    reasons: list[str] = []
    if data.marked_done:
        reasons.append("marked_done")
    if data.milestone_done:
        reasons.append("milestone")
    if data.key_node_done:
        reasons.append("key_node_done")
    if data.irreversible:
        reasons.append("irreversible")
    return tuple(reasons)


def _require_text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReviewValidationError(f"{where} 必须是非空字符串")
    return value


def _list(value: Any, where: str) -> list:
    if not isinstance(value, list):
        raise ReviewValidationError(f"{where} 必须是列表")
    return value


def _mapping(value: Any, where: str) -> Mapping:
    if not isinstance(value, Mapping):
        raise ReviewValidationError(f"{where} 必须是对象")
    return value


def validate_review_report(report: Any, *,
                           gate_passed: bool | None = None) -> Mapping:
    """Validate the CheckpointReview protocol output (fail-loud)."""
    report = _mapping(report, "review report")
    if report.get("protocol") != REVIEW_PROTOCOL:
        raise ReviewValidationError("protocol 必须是 checkpoint-review-v1")
    review_id = _require_text(report.get("review_id"), "review_id")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", review_id):
        raise ReviewValidationError("review_id 只能含字母数字._-")
    reviewer = _mapping(report.get("reviewer"), "reviewer")
    if reviewer.get("readonly") is not True:
        raise ReviewValidationError("reviewer.readonly 必须是 true")
    _require_text(reviewer.get("model"), "reviewer.model")
    _require_text(reviewer.get("session"), "reviewer.session")
    node = _mapping(report.get("node"), "node")
    _require_text(node.get("id"), "node.id")
    _require_text(node.get("kind"), "node.kind")
    if not isinstance(node.get("plan_revision"), int):
        raise ReviewValidationError("node.plan_revision 必须是整数")
    gate = _mapping(report.get("gate"), "gate")
    if gate.get("status") not in ("pass", "fail"):
        raise ReviewValidationError("gate.status 必须是 pass/fail")
    if gate_passed is not None:
        expected = "pass" if gate_passed else "fail"
        if gate.get("status") != expected:
            raise ReviewValidationError(
                f"gate.status 与实际门禁不一致（报告 {gate.get('status')}，实际 {expected}）")
    _list(report.get("artifacts"), "artifacts")
    if not report["artifacts"]:
        raise ReviewValidationError("artifacts 不能为空")
    for index, raw in enumerate(report["artifacts"]):
        artifact = _mapping(raw, f"artifacts[{index}]")
        _require_text(artifact.get("path"), f"artifacts[{index}].path")
        _require_text(artifact.get("content_hash"),
                      f"artifacts[{index}].content_hash")

    verdict = report.get("verdict")
    if verdict not in VERDICTS:
        raise ReviewValidationError(f"未知 verdict：{verdict!r}")
    blockers = 0
    for index, raw in enumerate(_list(report.get("findings"), "findings")):
        finding = _mapping(raw, f"findings[{index}]")
        _require_text(finding.get("id"), f"findings[{index}].id")
        if finding.get("category") not in CATEGORIES:
            raise ReviewValidationError(
                f"findings[{index}].category 不在协议集合")
        if finding.get("severity") not in SEVERITIES:
            raise ReviewValidationError(
                f"findings[{index}].severity 不在协议集合")
        for field in ("location", "wrong", "why", "fix", "reverify"):
            _require_text(finding.get(field), f"findings[{index}].{field}")
        refs = _list(finding.get("evidence_refs"),
                     f"findings[{index}].evidence_refs")
        if not refs:
            raise ReviewValidationError(
                f"findings[{index}].evidence_refs 不能为空")
        if finding["severity"] == "blocker":
            blockers += 1

    for index, raw in enumerate(_list(report.get("preserve"), "preserve")):
        preserve = _mapping(raw, f"preserve[{index}]")
        _require_text(preserve.get("item"), f"preserve[{index}].item")
        _require_text(preserve.get("reason"), f"preserve[{index}].reason")
        if not _list(preserve.get("evidence_refs"),
                     f"preserve[{index}].evidence_refs"):
            raise ReviewValidationError(
                f"preserve[{index}].evidence_refs 不能为空")
    for index, raw in enumerate(_list(
            report.get("assumption_check"), "assumption_check")):
        item = _mapping(raw, f"assumption_check[{index}]")
        _require_text(item.get("decision_id"),
                      f"assumption_check[{index}].decision_id")
        _require_text(item.get("basis_ref"),
                      f"assumption_check[{index}].basis_ref")
        if item.get("status") not in ASSUMPTION_STATUSES:
            raise ReviewValidationError(
                f"assumption_check[{index}].status 不在协议集合")
        if item["status"] == "invalidated" and verdict == "PROCEED":
            raise ReviewValidationError(
                "assumption invalidated 时 verdict 不能是 PROCEED")
    _list(report.get("not_reviewed"), "not_reviewed")
    _list(report.get("unverified"), "unverified")
    if not isinstance(report.get("human_required"), bool):
        raise ReviewValidationError("human_required 必须是 bool")
    _require_text(report.get("summary"), "summary")
    if verdict == "PROCEED" and gate_passed is False:
        raise ReviewValidationError("门禁 fail 时 verdict 不能是 PROCEED")
    if verdict == "PROCEED" and blockers:
        raise ReviewValidationError("有 blocker finding 时 verdict 不能是 PROCEED")
    return report


def _archive(root: pathlib.Path, report: Mapping, gate: LayerResult) -> pathlib.Path:
    reviews = root / "reviews"
    reviews.mkdir(parents=True, exist_ok=True)
    path = reviews / f"{report['review_id']}.json"
    if path.exists():
        raise FileExistsError(f"review archive already exists: {path}")
    payload = {
        "report": report,
        "gate_results": [asdict(result) for result in gate.results],
        "layer": gate.layer,
        "requires_review": gate.requires_review,
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def run_checkpoint_review(
    manifest,
    root: str | pathlib.Path,
    *,
    node_id: str,
    node_kind: str,
    plan_revision: int,
    reviewer: Callable[[ReviewRequest], Mapping[str, Any]],
    layer: str = "milestone",
    changed_paths: Sequence[str] = (),
    evidence_paths: Sequence[str] = (),
    context_paths: Sequence[str] = (),
    task_context: str = "",
    review_id: str = "",
    trigger: str = "",
    isolate: bool = True,
    observer: Callable[[str, Mapping[str, Any]], None] | None = None,
    gate_result: LayerResult | None = None,
) -> ReviewOutcome:
    """Run full gate then reviewer; validate and archive the report.

    The reviewer is injected by T15/DSH; this driver never creates a producer
    summary and never implements recursive review.
    """
    if layer not in LAYERS:
        raise ValueError(f"unknown gate layer: {layer!r}")
    root_path = pathlib.Path(root)
    if gate_result is not None:
        if gate_result.layer != layer:
            raise ValueError(
                f"provided gate_result layer {gate_result.layer!r} "
                f"does not match review layer {layer!r}")
        gate = gate_result
    else:
        gate = run_layer(
            manifest, layer, root_path,
            changed_paths=changed_paths, isolate=isolate,
        )
        _notify(observer, "gate.run", gate_payload(
            gate, source="checkpoint_review", changed_paths=changed_paths))
    request = ReviewRequest(
        root=root_path, node_id=node_id, node_kind=node_kind,
        plan_revision=plan_revision, layer=layer, trigger=trigger,
        gate=gate, changed_paths=tuple(changed_paths),
        evidence_paths=tuple(evidence_paths),
        context_paths=tuple(context_paths),
        task_context=task_context,
        review_id=review_id,
    )
    try:
        report = validate_review_report(
            reviewer(request), gate_passed=gate.passed)
        path = _archive(root_path, report, gate)
    except Exception as exc:
        _notify(observer, "review.run", review_payload(
            None, request=request, ok=False,
            error=f"{type(exc).__name__}: {exc}",
            source="checkpoint_review"))
        raise
    _notify(observer, "review.run", review_payload(
        report, request=request, archive_path=str(path), ok=True,
        source="checkpoint_review"))
    return ReviewOutcome(report=report, request=request, archive_path=path)


def _notify(observer, kind: str, payload: Mapping[str, Any]) -> None:
    """Runtime logging is auxiliary and must not break the review path."""
    if observer is None:
        return
    try:
        observer(kind, payload)
    except Exception:
        pass
