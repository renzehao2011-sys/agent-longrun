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
