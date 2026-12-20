"""Persistent human-review queue for O4 review blocks."""
from __future__ import annotations

import copy
import json
import pathlib
import uuid
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Mapping


QUEUE_FILE = "review.queue.json"


@dataclass(frozen=True)
class HumanReviewItem:
    id: str
    task_id: str
    plan_revision: int
    kind: str
    report: Mapping[str, Any] | None = None
    reason: str = ""
    status: str = "open"
    created_at: str = ""
    resolved_at: str = ""
    resolution: str = ""
    resolution_reason: str = ""


class ReviewQueue:
    def __init__(self, root: str | pathlib.Path) -> None:
        self.path = pathlib.Path(root) / QUEUE_FILE
        self._items = self._load()

    def _load(self) -> list[HumanReviewItem]:
        if not self.path.is_file():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        items = raw.get("items") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return []
        out = []
        for item in items:
            if not isinstance(item, dict):
                continue
            report = item.get("report")
            out.append(HumanReviewItem(
                id=str(item.get("id", "")),
                task_id=str(item.get("task_id", "")),
                plan_revision=int(item.get("plan_revision", 0)),
                kind=str(item.get("kind", "review_blocked")),
                report=report if isinstance(report, dict) else None,
                reason=str(item.get("reason", "")),
                status=str(item.get("status", "open")),
                created_at=str(item.get("created_at", "")),
                resolved_at=str(item.get("resolved_at", "")),
                resolution=str(item.get("resolution", "")),
                resolution_reason=str(item.get("resolution_reason", "")),
            ))
        return out

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "items": [
                {
                    **item.__dict__,
                    "report": copy.deepcopy(item.report),
                }
                for item in self._items
            ]
        }
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        tmp.replace(self.path)

    def items(self) -> tuple[HumanReviewItem, ...]:
        return tuple(self._items)

    def open_items(self) -> tuple[HumanReviewItem, ...]:
        return tuple(item for item in self._items if item.status == "open")

    def get(self, item_id: str) -> HumanReviewItem:
        for item in self._items:
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def add_blocked(self, task_id: str, plan_revision: int,
                    report: Mapping[str, Any], reason: str = "") -> HumanReviewItem:
        for item in self._items:
            if (item.status == "open" and item.task_id == task_id
                    and item.plan_revision == plan_revision
                    and item.kind == "review_blocked"):
                return item
        item = HumanReviewItem(
            id=f"HR-{uuid.uuid4().hex[:8]}",
            task_id=task_id,
            plan_revision=plan_revision,
            kind="review_blocked",
            report=copy.deepcopy(dict(report)),
            reason=reason,
            created_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        self._items.append(item)
        self.save()
        return item

    def add_failed(self, task_id: str, plan_revision: int,
                   error: str) -> HumanReviewItem:
        for item in self._items:
            if (item.status == "open" and item.task_id == task_id
                    and item.plan_revision == plan_revision
                    and item.kind == "review_failed"):
                return item
        item = HumanReviewItem(
            id=f"HR-{uuid.uuid4().hex[:8]}",
            task_id=task_id,
            plan_revision=plan_revision,
            kind="review_failed",
            report=None,
            reason=error,
            created_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        self._items.append(item)
        self.save()
        return item

    def open_for_kind(self, task_id: str, plan_revision: int,
                      kind: str) -> HumanReviewItem | None:
        for item in self._items:
            if (item.status == "open" and item.task_id == task_id
                    and item.plan_revision == plan_revision
                    and item.kind == kind):
                return item
        return None

    def open_for(self, task_id: str, plan_revision: int) -> HumanReviewItem | None:
        return self.open_for_kind(task_id, plan_revision, "review_blocked")

    def resolve(self, item_id: str, resolution: str, reason: str = "") -> HumanReviewItem:
        item = self.get(item_id)
        if item.status != "open":
            raise ValueError(f"human review already resolved: {item_id}")
        if resolution not in ("accepted", "changes_requested"):
            raise ValueError("resolution must be accepted or changes_requested")
        updated = replace(
            item, status="resolved", resolution=resolution,
            resolution_reason=reason,
            resolved_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        self._items = [updated if current.id == item_id else current
                       for current in self._items]
        self.save()
        return updated

    def reopen(self, item_id: str) -> HumanReviewItem:
        item = self.get(item_id)
        updated = replace(item, status="open", resolution="", resolution_reason="",
                          resolved_at="")
        self._items = [updated if current.id == item_id else current
                       for current in self._items]
        self.save()
        return updated

    def auto_resolve(self, task_id: str, plan_revision: int,
                     kind: str, reason: str = "") -> HumanReviewItem | None:
        item = self.open_for_kind(task_id, plan_revision, kind)
        if item is None:
            return None
        updated = replace(
            item, status="resolved", resolution="auto_resolved",
            resolution_reason=reason,
            resolved_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        self._items = [updated if current.id == item.id else current
                       for current in self._items]
        self.save()
        return updated
