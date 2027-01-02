"""Moved T9 workflow modules: anchors, questioner, clarify, minimal claims."""
from __future__ import annotations

import json

import pytest

from workflow import claims as C
from workflow import clarify as Q
from workflow import code_anchors as CA
from workflow import questioner as QN
from workflow import requirements as R
from workflow import store

Q1 = {
    "field": "accept",
    "question": "输入校验要先于计算吗？",
    "options": ["先校验", "先计算"],
    "default": "先校验",
    "impact": "src/a.py 的入口顺序",
}


def _root(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(
        "def add(x, y):\n    return x + y\n", encoding="utf-8")
    return tmp_path


def _ir(ambiguity):
    return {
        "intent": "mutate", "task": "给 add 加输入校验",
        "scope": {"paths": []},
        "mandate": {"id": "m", "intent": "mutate", "risk": "L1",
                    "scope": {"paths": []}},
        "ambiguity": ambiguity,
    }


def test_requirements_anchors_and_nested_sections():
    text = "## A1 first\nbody\n### nested\nmore\n## A2 second\nbody2\n"
    assert R.anchors(text) == ["A1", "A2"]
    assert "more" in R.section(text, "A1")
    assert "body2" not in R.section(text, "A1")


def test_code_anchors_no_body_leak():
    src = "def helper(n):\n    secret = n + 1\n    return secret\n"
    out = CA.anchors(src)
    assert "def helper(n)" in out
    assert "secret" not in out


def test_questioner_and_clarify_answer_claim(tmp_path):
    root = _root(tmp_path)
    amb = QN.propose_ambiguity(
        "给 add 加输入校验", root, paths=["src/a.py"],
        call=lambda *_: {"text": json.dumps(
            {"ambiguity": [Q1]}, ensure_ascii=False)})
    ir = _ir(amb)
    conn = store.connect(root / "app.db")
    result = Q.clarify(ir, root, conn, answerer=lambda q: "先校验")
    assert result.ok and result.asked == ["A1"]
    data = R.fields((root / "REQUIREMENTS.md").read_text(encoding="utf-8"), "A1")
    assert data["answer"] == "先校验"
    row = conn.execute(
        "SELECT status, files FROM claims WHERE kind='answer'").fetchone()
    assert row["status"] == C.BACKED
    assert json.loads(row["files"]) == ["REQUIREMENTS.md#A1"]


def test_answer_claim_stales_only_its_anchor(tmp_path):
    root = _root(tmp_path)
    (root / "REQUIREMENTS.md").write_text(
        "## A1 first\nbody-a\n## A2 second\nbody-b\n", encoding="utf-8")
    conn = store.connect(root / "app.db")
    cid = C.append(
        conn, "A1 answer", kind="answer",
        ev=C.Evidence("answer", ["REQUIREMENTS.md#A1"], node="A1"),
        root=root)
    assert C.verify(conn, cid, root) == C.BACKED
    text = (root / "REQUIREMENTS.md").read_text(encoding="utf-8")
    (root / "REQUIREMENTS.md").write_text(
        text.replace("body-b", "body-b2"), encoding="utf-8")
    assert C.verify(conn, cid, root) == C.BACKED
    (root / "REQUIREMENTS.md").write_text(
        text.replace("body-a", "body-a2"), encoding="utf-8")
    assert C.verify(conn, cid, root) == C.STALE


def test_clarify_headless_assume_uses_minimal_store(tmp_path):
    root = _root(tmp_path)
    conn = store.connect(root / "app.db")
    result = Q.clarify(_ir([Q1]), root, conn, allow_assume=True)
    assert result.ok and result.assumed == ["A1"]
    assert "A1" in (root / "ASK_QUEUE.md").read_text(encoding="utf-8")


def test_question_metadata_persists_and_duplicate_question_reuses_anchor(
    tmp_path,
):
    root = _root(tmp_path)
    conn = store.connect(root / "app.db")
    question = dict(
        Q1, category="acceptance", key_node_ref="K1")
    result = Q.clarify(_ir([question]), root, conn,
                       answerer=lambda q: "先校验")
    assert result.ok and result.asked == ["A1"]
    text = (root / "REQUIREMENTS.md").read_text(encoding="utf-8")
    data = R.fields(text, "A1")
    assert data["category"] == "acceptance"
    assert data["key_node_ref"] == "K1"
    assert result.questions[0].category == "acceptance"

    result2 = Q.clarify(_ir([dict(question)]), root, conn,
                        answerer=lambda q: "先校验")
    assert result2.ok and result2.reused == ["A1"]
    text = (root / "REQUIREMENTS.md").read_text(encoding="utf-8")
    assert R.anchors(text) == ["A1"]
    assert Q.parse_questions([dict(question), dict(question)])[0].id == "A1"


def test_question_metadata_validation_and_questioner_context(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(ValueError, match="field"):
        Q.parse_questions([dict(Q1, field="两个字段 不允许")])
    with pytest.raises(ValueError, match="category"):
        Q.parse_questions([dict(Q1, category="unknown")])
    prompt = QN.build_questioner_prompt(
        "给 add 加校验", root, plan="P1", gaps=["缺验收"],
        context={"framework": "F1", "tasks": [{"id": "T1"}]},
    )
    assert "结构化规划上下文" in prompt
    assert '"framework": "F1"' in prompt
    assert "category" in QN.QUESTIONER_SYSTEM
