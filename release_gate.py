"""REL-GATE-1: machine-readable release gate.

Every release must record all seven required checks with an explicit
``done`` / ``not_run`` / ``blocked`` status plus a reason and evidence list.
Missing items, missing reasons, missing evidence for done items, and any
mandatory ``not_run`` or ``blocked`` item fail the release gate.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

RELEASE_GATE_VERSION = "rel-gate-1"
STATUSES = ("done", "not_run", "blocked")
ITEMS: tuple[tuple[str, str], ...] = (
    ("feature_completeness", "功能完整性"),
    ("core_path", "核心链路"),
    ("regression_tests", "回归测试"),
    ("architecture_consistency", "架构一致性"),
    ("error_dataset", "错误集"),
    ("documentation", "文档"),
    ("release_status", "发布状态"),
)
ITEM_IDS = tuple(item_id for item_id, _ in ITEMS)
TITLES = dict(ITEMS)


@dataclass(frozen=True)
class ReleaseGateItem:
    id: str
    status: str
    reason: str
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.id not in TITLES:
            raise ValueError(f"unknown release gate item: {self.id!r}")
        if self.status not in STATUSES:
            raise ValueError(
                f"{self.id}: status must be one of {STATUSES}")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError(f"{self.id}: reason is required")
        if not isinstance(self.evidence, (tuple, list)):
            raise ValueError(f"{self.id}: evidence must be a list")
        if any(not isinstance(item, str) or not item.strip()
               for item in self.evidence):
            raise ValueError(
                f"{self.id}: evidence entries must be non-empty strings")
        if self.status == "done" and not self.evidence:
            raise ValueError(f"{self.id}: done requires at least one evidence")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": TITLES[self.id],
            "status": self.status,
            "reason": self.reason,
            "evidence": list(self.evidence),
        }


@dataclass(frozen=True)
class ReleaseGateResult:
    version: str
    items: tuple[ReleaseGateItem, ...]
    overall: str
    passed: bool
    counts: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "protocol": RELEASE_GATE_VERSION,
            "version": self.version,
            "overall": self.overall,
            "passed": self.passed,
            "counts": dict(self.counts),
            "items": [item.to_dict() for item in self.items],
        }


def _item_from_raw(raw: Mapping[str, Any]) -> ReleaseGateItem:
    evidence = raw.get("evidence", [])
    if not isinstance(evidence, list):
        raise ValueError("item evidence must be a list")
    return ReleaseGateItem(
        id=str(raw.get("id", "")),
        status=str(raw.get("status", "")),
        reason=str(raw.get("reason", "")),
        evidence=tuple(str(item) for item in evidence),
    )


def evaluate_release_gate(manifest: Mapping[str, Any]) -> ReleaseGateResult:
    if not isinstance(manifest, Mapping):
        raise ValueError("release gate manifest must be an object")
    version = manifest.get("version", "")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("release gate manifest requires non-empty version")
    raw_items = manifest.get("items")
    if not isinstance(raw_items, list):
        raise ValueError("release gate manifest requires items list")
    items: list[ReleaseGateItem] = []
    seen: set[str] = set()
    for raw in raw_items:
        if not isinstance(raw, Mapping):
            raise ValueError("release gate item must be an object")
        item = _item_from_raw(raw)
        if item.id in seen:
            raise ValueError(f"duplicate release gate item: {item.id}")
        seen.add(item.id)
        items.append(item)
    missing = [item_id for item_id in ITEM_IDS if item_id not in seen]
    if missing:
        raise ValueError(f"missing release gate items: {missing}")
    extra = sorted(seen - set(ITEM_IDS))
    if extra:
        raise ValueError(f"unknown release gate items: {extra}")
    ordered = tuple(
        next(item for item in items if item.id == item_id)
        for item_id in ITEM_IDS)
    counts = {status: 0 for status in STATUSES}
    for item in ordered:
        counts[item.status] += 1
    if counts["blocked"]:
        overall = "blocked"
    elif counts["not_run"]:
        overall = "not_run"
    else:
        overall = "done"
    return ReleaseGateResult(
        version=version.strip(),
        items=ordered,
        overall=overall,
        passed=overall == "done" and all(
            item.status == "done" for item in ordered),
        counts=counts,
    )


def load_manifest(path: str | pathlib.Path) -> Mapping[str, Any]:
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError("release gate manifest must be an object")
    return data


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="release_gate.py")
    parser.add_argument(
        "--manifest", required=True,
        help="JSON with version + all 7 release gate items")
    args = parser.parse_args(argv)
    try:
        result = evaluate_release_gate(load_manifest(args.manifest))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps(
            {"protocol": RELEASE_GATE_VERSION, "passed": False,
             "error": str(exc)},
            ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
