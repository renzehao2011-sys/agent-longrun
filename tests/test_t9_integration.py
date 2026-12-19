"""T9 -> T15 integration: real agent-pap questioner/clarify through planning_loop.

The sibling checkout is only a development fixture until O0 pins the
agent-pap public entry; tests skip if the checkout is not present.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

from planning_loop import PlanDraft, run_initial_planning


def _agent_pap_root() -> pathlib.Path | None:
    candidates = []
    if os.environ.get("AGENT_PAP_ROOT"):
        candidates.append(pathlib.Path(os.environ["AGENT_PAP_ROOT"]))
    candidates.extend([
        pathlib.Path(__file__).resolve().parents[2] / "agent-pap",
        pathlib.Path("/root/workspace/agent-pap"),
    ])
    for candidate in candidates:
        if (candidate / "pap" / "questioner.py").is_file():
            return candidate
    return None


def test_real_t9_questioner_clarify_roundtrip(tmp_path):
    agent_pap = _agent_pap_root()
    if agent_pap is None:
        pytest.skip("agent-pap sibling checkout not available")
    sys.path.insert(0, str(agent_pap))
    from pap import clarify, questioner, store

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(
        "def add(x, y):\n    return x + y\n", encoding="utf-8")
    conn = store.connect(tmp_path / "app.db")

    q1 = {
        "field": "accept",
        "question": "输入校验要先于计算吗？",
        "options": ["先校验", "先计算"],
        "default": "先校验",
        "impact": "src/a.py 的入口顺序",
    }
    q2 = {
        "field": "verify",
        "question": "负数输入的验收测试要新增吗？",
        "options": ["新增", "沿用现有"],
        "default": "新增",
        "impact": "tests/test_a.py",
    }
    seen = []

    def fake_model(system, user, budget):
        seen.append(user)
        if "负数输入的验收方式未定" in user:
            return {"text": json.dumps({"ambiguity": [q2]}, ensure_ascii=False)}
        return {"text": json.dumps({"ambiguity": [q1]}, ensure_ascii=False)}

    def ask(task, root, *, plan="", gaps=None):
        return questioner.propose_ambiguity(
            task, root, paths=["src/a.py"], plan=plan, gaps=gaps,
            call=fake_model,
        )

    planner_calls = []

    def plan(task, root, *, plan, gaps, round_no, clarification):
        planner_calls.append((plan, gaps, clarification.asked))
        if round_no == 1:
            return PlanDraft(
                plan="P1", gaps=("负数输入的验收方式未定",),
                framework="F1", key_nodes=("M1",),
            )
        return PlanDraft(
            plan="P2", framework="F2", key_nodes=("M1", "M2"),
        )

    confirmed = []
    result = run_initial_planning(
        "给 add 加输入校验", tmp_path, conn,
        questioner=ask,
        clarifier=clarify.clarify,
        planner=plan,
        confirm=lambda draft: confirmed.append(draft) or True,
        answerer=lambda q: q.default,
    )

    assert result.status == "ready"
    assert result.plan.plan == "P2"
    assert [round_.asked for round_ in result.rounds] == [("A1",), ("A2",)]
    assert planner_calls[0][1] == ()
    assert planner_calls[1][1] == ("负数输入的验收方式未定",)
    assert any("负数输入的验收方式未定" in text for text in seen)
    assert confirmed[0].key_nodes == ("M1", "M2")
    requirements = (tmp_path / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert "先校验" in requirements and "新增" in requirements
