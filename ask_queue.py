"""Ask queue for decisions assumed while no reviewer is available."""
from __future__ import annotations

import pathlib

from decision_gate import DecisionRecord


def append_assumed_decisions(path: str | pathlib.Path,
                             decisions: tuple[DecisionRecord, ...],
                             reason: str) -> pathlib.Path:
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else (
        "# ASK QUEUE\n\n"
        "> headless 运行按推荐方案 ASSUME 的决策。\n"
    )
    for decision in decisions:
        if f"## {decision.id}" in text:
            continue
        option = next(
            item for item in decision.options
            if item.id == decision.recommendation)
        options = "; ".join(
            f"{item.id}={item.summary}" for item in decision.options)
        text += (
            f"\n## {decision.id}\n"
            f"- 问题：{decision.question}\n"
            f"- 推荐：{option.id} — {option.summary}\n"
            f"- 备选：{options}\n"
            f"- 影响：{decision.impact}\n"
            f"- 原因：{reason}\n"
            f"- 来源：ASSUME\n"
        )
    path.write_text(text, encoding="utf-8")
    return path


def mark_resolution(path: str | pathlib.Path, item_id: str,
                    answer: str, reason: str = "", *,
                    label: str = "人工", source: str = "") -> pathlib.Path:
    """Append a resolution to an existing ASK_QUEUE section once."""
    path = pathlib.Path(path)
    if not path.is_file():
        return path
    text = path.read_text(encoding="utf-8")
    start = text.find(f"## {item_id}\n")
    if start < 0:
        return path
    next_heading = text.find("\n## ", start + len(item_id) + 4)
    end = next_heading if next_heading >= 0 else len(text)
    section = text[start:end].rstrip()
    if "- 状态：resolved" not in section:
        extra = f"- {label}来源：{source}\n" if source else ""
        section += (
            f"\n- {label}回答：{answer}\n"
            f"- {label}原因：{reason}\n"
            f"{extra}"
            "- 状态：resolved\n"
        )
        text = text[:start] + section + "\n\n" + text[end:].lstrip("\n")
        path.write_text(text, encoding="utf-8")
    return path


def mark_human_resolution(path: str | pathlib.Path, item_id: str,
                          answer: str, reason: str = "") -> pathlib.Path:
    """Backward-compatible human resolution label."""
    return mark_resolution(path, item_id, answer, reason, label="人工")
