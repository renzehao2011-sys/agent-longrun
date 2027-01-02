"""JSON output protocol parser for the structured-output experiment."""
from __future__ import annotations

import pytest

from core.json_protocol import parse_json_response
from core.protocol import ProtocolError


def test_json_protocol_parses_function_and_replace_actions():
    response = parse_json_response(
        '{"s":"ok","actions":[{"type":"mut","path":"src/a.py",'
        '"func":"f","code":"def f():\\n    return 2"}],'
        '"note":"fix f"}'
    )
    assert response.status == "ok"
    assert response.note == "fix f"
    assert response.actions[0].path == "src/a.py"
    assert response.actions[0].target == "f"
    assert response.code == "def f():\n    return 2"
    replace = parse_json_response(
        '{"s":"ok","actions":[{"type":"replace",'
        '"path":"src/a.py","code":"def f():\\n    return 2"}],'
        '"note":""}'
    )
    assert replace.actions[0].path == "src/a.py"
    assert replace.code == "def f():\n    return 2"


def test_json_protocol_accepts_fence_and_rejects_invalid_actions():
    fenced = parse_json_response(
        '```json\n{"s":"need","actions":[{"type":"need",'
        '"path":"src/a.py"}],"note":""}\n```'
    )
    assert fenced.status == "need"
    assert fenced.actions[0].target == "src/a.py"
    with pytest.raises(ProtocolError):
        parse_json_response('{"s":"ok","actions":[],"note":""}')
    with pytest.raises(ProtocolError):
        parse_json_response('{"s":"ok","actions":[{"type":"mut",'
                            '"path":"src/a.py","func":"f"}],"note":""}')


def test_json_protocol_parses_optional_decisions():
    response = parse_json_response(
        '{"s":"ok","actions":[{"type":"mut","path":"src/a.py",'
        '"func":"f","code":"def f():\\n    return 2"}],'
        '"note":"fix f","decisions":[{"id":"D1","title":"选 A/B"}]}'
    )
    assert response.decisions == ({"id": "D1", "title": "选 A/B"},)
    with pytest.raises(ProtocolError) as exc:
        parse_json_response(
            '{"s":"need","actions":[],"note":"",'
            '"decisions":["not-an-object"]}'
        )
    assert exc.value.code == "E_BAD_DECISION"
