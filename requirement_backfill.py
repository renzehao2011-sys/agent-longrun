"""Human backfill for T9 ASSUME requirement answers."""
from __future__ import annotations

import importlib
import pathlib

from agent_pap import import_agent_pap
from ask_queue import mark_human_resolution


def answer_assumed_requirement(root: str | pathlib.Path, question_id: str,
                               answer: str, reason: str = "") -> dict:
    """Replace a T9 ASSUME answer with a human answer and record a claim.

    Only REQUIREMENTS sections whose source is ASSUME can be backfilled;
    existing user answers are never overwritten.
    """
    root = pathlib.Path(root)
    import_agent_pap()
    requirements = importlib.import_module("pap.requirements")
    claims = importlib.import_module("pap.claims")
    store = importlib.import_module("pap.store")
    clarify = importlib.import_module("pap.clarify")

    req_path = root / "REQUIREMENTS.md"
    if not req_path.is_file():
        raise ValueError("REQUIREMENTS.md not found")
    text = req_path.read_text(encoding="utf-8")
    data = requirements.fields(text, question_id)
    if data is None:
        raise KeyError(question_id)
    if data.get("source") != "ASSUME":
        raise ValueError(
            f"{question_id} 不是 ASSUME（source={data.get('source')!r}），不覆盖")
    value = answer.strip()
    if not value or value == clarify.OTHER:
        raise ValueError("answer must be concrete")
    if value in clarify.VAGUE and value not in (data.get("options") or []):
        raise ValueError("answer is too vague")
    new_text = requirements.set_answer(text, question_id, value, "user")
    req_path.write_text(new_text, encoding="utf-8")
    conn = store.connect(root / "app.db")
    claim_id = claims.append(
        conn,
        f"{question_id}：{data.get('question', '')} -> {value}（来源：user）",
        kind="answer",
        ev=claims.Evidence(
            "answer", [f"REQUIREMENTS.md#{question_id}"], node=question_id),
        root=root,
    )
    mark_human_resolution(
        root / "ASK_QUEUE.md", question_id, value, reason)
    return {"question_id": question_id, "answer": value,
            "claim_id": claim_id}
