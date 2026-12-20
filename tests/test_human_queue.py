"""Unified human queue view across review/decision/ask queues."""
from __future__ import annotations

from decision_gate import DecisionQueue, DecisionRecord, Option
from decision_store import DecisionStore
from human_queue import collect_human_items, render_human_items
from review_queue import ReviewQueue


def test_collects_review_decision_and_ask_items(tmp_path):
    review = ReviewQueue(tmp_path).add_blocked(
        "T1", 2,
        {"verdict": "ASK_ME", "summary": "需要人工判断"},
        reason="review verdict: ASK_ME",
    )
    DecisionStore(tmp_path).save(DecisionQueue((
        DecisionRecord(
            id="D1", title="入口方案", question="选 A？",
            options=(Option("A", "A"), Option("B", "B")),
            recommendation="A",
        ),
    )))
    (tmp_path / "ASK_QUEUE.md").write_text(
        "# ASK QUEUE\n\n## A1\n- 问题：范围？\n- 来源：ASSUME\n",
        encoding="utf-8",
    )
    items = collect_human_items(tmp_path)
    assert {(item.kind, item.id) for item in items} == {
        ("review", review.id),
        ("decision", "D1"),
        ("ask", "A1"),
    }
    text = render_human_items(items)
    assert "# Reviews" in text and "# Decisions" in text and "# ASK_QUEUE" in text
    assert "需要人工判断" in text and "入口方案" in text
