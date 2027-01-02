"""Own core output protocol: parser, action grammar and failure codes."""
from __future__ import annotations

import json

import pytest

from core.protocol import (
    Mutate,
    Observe,
    PROTOCOL_HINT,
    ProtocolError,
    Replace,
    build_response,
    parse_response,
)


def test_build_and_parse_mutate_response():
    text = build_response(
        status="ok",
        actions=["- mut: src/a.py#/f"],
        note="fix f",
        code="def f():\n    return 2\n",
    )
    response = parse_response(text)
    assert response.status == "ok"
    assert response.note == "fix f"
    assert "return 2" in response.code
    assert response.actions == (
        Mutate("src/a.py", "f", kind="function"),
    )


def test_parse_need_docstring_json_and_replace():
    text = "\n".join([
        "=== META ===", "s: ok", "=== DELTA ===",
        "- need: observe src/a.py",
        "- mut: src/a.py#/f.__doc__",
        "- mut: src/cfg.json#/a/b set {\"x\": 1}",
        "=== NOTE ===", "ok",
    ])
    response = parse_response(text)
    assert response.actions == (
        Observe("src/a.py"),
        Mutate("src/a.py", "f", kind="docstring"),
        Mutate("src/cfg.json", "/a/b", kind="json", value={"x": 1}),
    )


def test_parse_replace_action():
    text = build_response(
        status="ok", actions=["- replace: src/b.py"], note="rewrite",
        code="x = 1\n",
    )
    response = parse_response(text)
    assert response.actions == (Replace("src/b.py"),)


def test_parse_decision_line_alongside_mutation():
    decision = {"id": "D1", "title": "选 A/B", "question": "走哪条？"}
    text = build_response(
        status="ok",
        actions=[
            "- mut: src/a.py#/f",
            "- decision: " + json.dumps(decision, ensure_ascii=False),
        ],
        note="fix",
        code="def f():\n    return 2\n",
    )
    response = parse_response(text)
    assert response.actions == (Mutate("src/a.py", "f", kind="function"),)
    assert response.decisions == (decision,)


def test_bad_decision_line_is_rejected():
    text = build_response(
        status="ok", actions=["- mut: src/a.py#/f"],
        note="fix", code="def f():\n    return 2\n",
    ).replace("=== NOTE ===", "- decision: {bad\n=== NOTE ===")
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == "E_BAD_DECISION"


def test_code_block_after_note_does_not_count_as_note():
    long_code = "x" * 400
    text = build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="short",
        code=f"def f():\n    return {long_code!r}\n",
    )
    response = parse_response(text)
    assert response.note == "short"


def test_note_limit_is_enforced():
    text = build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="x" * 121,
        code="def f():\n    return 2\n",
    )
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == "E_UNPARSABLE"
    assert "NOTE" in str(exc.value)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("plain text", "E_UNPARSABLE"),
        ('<tool_call>{"name": "act"}</tool_call>', "E_ACTION_CHANNEL"),
        ("=== NOTE ===\n=== META ===\n=== DELTA ===", "E_UNPARSABLE"),
        ("=== META ===\ns: maybe\n=== DELTA ===\n=== NOTE ===", "E_UNPARSABLE"),
    ],
)
def test_invalid_responses_are_classified(text, code):
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == code


def test_ok_without_action_is_rejected():
    with pytest.raises(ProtocolError) as exc:
        parse_response(build_response(status="ok", actions=(), note="done"))
    assert exc.value.code == "E_EMPTY_DELTA"


def test_need_without_action_is_allowed():
    response = parse_response(
        build_response(status="need", actions=(), note="need input")
    )
    assert response.status == "need" and response.actions == ()


def test_code_without_action_line_is_rejected():
    text = "\n".join([
        "=== META ===", "s: ok", "=== DELTA ===", "=== NOTE ===", "x",
        "```python", "def f():", "    return 2", "```",
    ])
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == "E_BAD_MUT"


def test_zone_headers_inside_fenced_code_are_ignored():
    code = (
        'PROTOCOL_HINT = """\n'
        '=== META ===\n'
        's: ok\n'
        '=== DELTA ===\n'
        '=== NOTE ===\n'
        '"""\n'
    )
    text = build_response(
        status="ok", actions=["- mut: src/a.py#/HINT"], note="update",
        code=code,
    )
    response = parse_response(text)
    assert response.actions[0].target == "HINT"
    assert "=== META ===" in response.code


def test_duplicate_adjacent_zone_header_is_tolerated():
    text = (
        "=== META ===\n"
        "s: ok\n"
        "=== DELTA ===\n"
        "- need: observe src/a.py\n"
        "=== NOTE ===\n"
        "first\n"
        "=== NOTE ===\n"
        "second\n"
    )
    response = parse_response(text)
    assert response.status == "ok"
    assert response.actions == (Observe("src/a.py"),)
    assert response.note == "first second"


def test_multiple_code_actions_are_rejected():
    text = build_response(
        actions=["- mut: src/a.py#/f", "- mut: src/b.py#/g"],
        code="def f():\n    return 2\n",
    )
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == "E_BAD_MUT"


@pytest.mark.parametrize(
    "action",
    [
        "- mut: src/a.py",
        "- mut: src/a.py#/f set nope",
        "- mut: src/a.txt#/f",
        "- need: search foo",
        "- replace:",
        "- mut: src/cfg.json#/a set {bad json}",
    ],
)
def test_malformed_action_lines(action):
    text = "\n".join([
        "=== META ===", "s: ok", "=== DELTA ===", action, "=== NOTE ===", "x",
    ])
    with pytest.raises(ProtocolError) as exc:
        parse_response(text)
    assert exc.value.code == "E_BAD_MUT"


def test_legacy_extra_meta_fields_are_ignored():
    text = "\n".join([
        "=== META ===", "s: ok", "conf: 0.9", "next: ME", "intent: mutate",
        "=== DELTA ===", "- mut: src/a.py#/f", "=== NOTE ===", "x",
        "```python", "def f():", "    return 2", "```",
    ])
    response = parse_response(text)
    assert response.status == "ok"
    assert response.actions[0].path == "src/a.py"


def test_protocol_hint_documents_variable_mut_and_big_file_limit():
    assert "模块级常量/变量" in PROTOCOL_HINT
    assert "150" in PROTOCOL_HINT
