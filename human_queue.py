"""Read-only aggregate view of T15's human-facing queues."""
from __future__ import annotations

import pathlib
import re
from dataclasses import asdict, dataclass

from decision_store import DecisionStore
from hitl import HitlStore
from review_queue import ReviewQueue


@dataclass(frozen=True)
class HumanItem:
    kind: str
    id: str
    title: str
    status: str
    detail: str = ""
    task_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _ask_items(root: pathlib.Path) -> tuple[HumanItem, ...]:
    path = root / "ASK_QUEUE.md"
    if not path.is_file():
        return ()
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^##\s+", text)
    items = []
    for section in sections[1:]:
        lines = section.splitlines()
        if not lines:
            continue
        item_id = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        if "- 状态：resolved" in body:
            continue
        items.append(HumanItem(
            kind="ask", id=item_id, title=item_id,
            status="assumed", detail=body,
        ))
    return tuple(items)


def _hitl_items(root: pathlib.Path) -> tuple[HumanItem, ...]:
    store = HitlStore(root)
    if not store.exists:
        return ()
    items = []
    for record in store.pending_requests():
        items.append(HumanItem(
            kind="hitl", id=str(record.get("id")), title=(
                f"{record.get('kind', '')} {record.get('risk', '')}".strip()),
            status="pending",
            detail=str(record.get("risk_reason", "")),
        ))
    return tuple(items)


def collect_human_items(root: str | pathlib.Path) -> tuple[HumanItem, ...]:
    root_path = pathlib.Path(root)
    items: list[HumanItem] = []
    for review in ReviewQueue(root_path).open_items():
        report = review.report or {}
        items.append(HumanItem(
            kind="review", id=review.id,
            title=(
                f"{review.task_id} {report.get('verdict', '')}".strip()
                if report else f"{review.task_id} {review.kind}"
            ),
            status="open",
            detail=str(report.get("summary", "") or review.reason),
            task_id=review.task_id,
        ))
    store = DecisionStore(root_path)
    if store.exists():
        for decision in store.load().queue.open_records():
            items.append(HumanItem(
                kind="decision", id=decision.id, title=decision.title,
                status=decision.status, detail=decision.question,
                task_id="",
            ))
    items.extend(_ask_items(root_path))
    items.extend(_hitl_items(root_path))
    return tuple(items)


def render_human_items(items: tuple[HumanItem, ...]) -> str:
    if not items:
        return "当前没有开放的人工队列项。"
    lines = []
    for kind, label in (("review", "Reviews"),
                        ("decision", "Decisions"),
                        ("ask", "ASK_QUEUE"),
                        ("hitl", "HITL approvals")):
        group = [item for item in items if item.kind == kind]
        if not group:
            continue
        lines.append(f"# {label}")
        for item in group:
            suffix = f" task={item.task_id}" if item.task_id else ""
            lines.append(f"- {item.id} [{item.status}]{suffix}: "
                         f"{item.title} :: {item.detail}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
