"""Optional JSON output protocol for structured-output experiments.

This is deliberately separate from the production text envelope in
``core.protocol``.  The experiment can compare:

- text envelope (no response_format)
- JSON prompt only (no response_format)
- JSON object mode (response_format={"type":"json_object"})
- JSON schema mode (response_format={"type":"json_schema",...})
"""
from __future__ import annotations

import json
from typing import Any

from core.protocol import (
    NOTE_LIMIT,
    STATUSES,
    Mutate,
    Observe,
    ProtocolError,
    Replace,
    Response,
)


JSON_PROTOCOL_HINT = """

# 输出格式（JSON，必须遵守）
只输出一个 JSON 对象，不要 Markdown 代码围栏或其它文本。
字段：{"s":"ok|partial|fail|need","actions":[...],"note":"...","decisions":[...]}
actions 每项只能是：
- {"type":"need","path":"src/a.py"}
- {"type":"mut","path":"src/a.py","func":"f","kind":"function","code":"完整函数源码"}
- {"type":"mut","path":"src/a.py","func":"f","kind":"docstring","code":"docstring 文本"}
- {"type":"mut","path":"src/a.json","kind":"json","pointer":"/a","value":...}
- {"type":"replace","path":"src/a.py","code":"完整文件内容"}
可选 decisions 每项是 DecisionRecord JSON（id/title/question/options/recommendation；
options 至少 2 个，含 id/summary），用于影响后续/验收/范围的选择；不要滥用。
一轮只能有一个需要 code 的动作；路径逐字照抄任务给出的路径；
不要输出 tool_call 或函数调用标记；verify 由执行体跑测试，不要自称 PASS；
ok/partial 必须有 action；need/fail 可无 action；note <=120 字符。
"""


JSON_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "s": {"type": "string", "enum": ["ok", "partial", "fail", "need"]},
        "actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": ["need", "mut", "replace"],
                    },
                    "path": {"type": "string"},
                    "func": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["function", "docstring", "json"],
                    },
                    "pointer": {"type": "string"},
                    "code": {"type": "string"},
                    "value": {
                        "type": [
                            "object", "array", "string", "number",
                            "integer", "boolean", "null",
                        ],
                    },
                },
                "required": ["type", "path"],
                "additionalProperties": False,
            },
        },
        "note": {"type": "string"},
        "decisions": {
            "type": "array",
            "items": {"type": "object"},
        },
    },
    "required": ["s", "actions", "note"],
    "additionalProperties": False,
}


def _strip_fence(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _action_from_json(raw: Any) -> tuple[Observe | Replace | Mutate, str]:
    if not isinstance(raw, dict):
        raise ProtocolError("E_BAD_MUT", "actions 每项必须是对象")
    kind = raw.get("type")
    path = raw.get("path")
    if kind not in ("need", "mut", "replace"):
        raise ProtocolError("E_BAD_MUT", f"未知 action type：{kind!r}")
    if not isinstance(path, str) or not path.strip():
        raise ProtocolError("E_BAD_MUT", "action 缺少 path")
    path = path.strip()
    if kind == "need":
        return Observe(path), ""
    if kind == "replace":
        code = raw.get("code")
        if not isinstance(code, str) or not code.strip():
            raise ProtocolError("E_BAD_MUT", "replace 缺少 code")
        return Replace(path), code
    mut_kind = raw.get("kind", "function")
    if mut_kind == "json":
        pointer = raw.get("pointer")
        if not isinstance(pointer, str) or not pointer.startswith("/"):
            raise ProtocolError("E_BAD_MUT", "mut json 缺少合法 pointer")
        if not path.endswith((".json", ".yaml", ".yml")):
            raise ProtocolError(
                "E_BAD_MUT", f"mut json 只支持 .json/.yaml/.yml：{path}")
        if "value" not in raw:
            raise ProtocolError("E_BAD_MUT", "mut json 缺少 value")
        return Mutate(path, pointer, kind="json", value=raw["value"]), ""
    if mut_kind not in ("function", "docstring"):
        raise ProtocolError("E_BAD_MUT", f"未知 mut kind：{mut_kind!r}")
    func = raw.get("func")
    code = raw.get("code")
    if not isinstance(func, str) or not func.strip():
        raise ProtocolError("E_BAD_MUT", "mut 缺少 func")
    if not path.endswith(".py"):
        raise ProtocolError("E_BAD_MUT", f"mut 只支持 .py 文件：{path}")
    if not isinstance(code, str) or not code.strip():
        raise ProtocolError("E_BAD_MUT", "mut 缺少 code")
    return Mutate(path, func.strip(), kind=mut_kind), code


def parse_json_response(text: str) -> Response:
    """Parse one JSON-protocol reply; map all failures to ProtocolError."""
    if not isinstance(text, str) or not text.strip():
        raise ProtocolError("E_UNPARSABLE", "模型输出为空")
    stripped = _strip_fence(text)
    try:
        data = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise ProtocolError(
            "E_UNPARSABLE", f"JSON 不合法：{exc.msg}") from exc
    if not isinstance(data, dict):
        raise ProtocolError("E_UNPARSABLE", "JSON 顶层必须是对象")
    status = data.get("s")
    if status not in STATUSES:
        raise ProtocolError(
            "E_UNPARSABLE",
            f"s 必须是 {'|'.join(STATUSES)}，收到 {status!r}",
        )
    raw_actions = data.get("actions", [])
    if not isinstance(raw_actions, list):
        raise ProtocolError("E_BAD_MUT", "actions 必须是数组")
    actions: list[Observe | Replace | Mutate] = []
    code_actions: list[str] = []
    for raw in raw_actions:
        action, code = _action_from_json(raw)
        actions.append(action)
        if code:
            code_actions.append(code)
    if len(code_actions) > 1:
        raise ProtocolError("E_BAD_MUT", "一轮只能有一个需要 code 的动作")
    note = data.get("note", "")
    if not isinstance(note, str):
        raise ProtocolError("E_UNPARSABLE", "note 必须是字符串")
    note = " ".join(note.split())
    if len(note) > NOTE_LIMIT:
        raise ProtocolError("E_UNPARSABLE", f"NOTE 超 {NOTE_LIMIT} 字")
    if not actions and status in ("ok", "partial"):
        raise ProtocolError("E_EMPTY_DELTA", "s=ok/partial 但没有 actions")
    raw_decisions = data.get("decisions", [])
    if not isinstance(raw_decisions, list):
        raise ProtocolError("E_BAD_DECISION", "decisions 必须是数组")
    decisions = []
    for item in raw_decisions:
        if not isinstance(item, dict):
            raise ProtocolError(
                "E_BAD_DECISION", "decisions 每项必须是对象")
        decisions.append(dict(item))
    return Response(
        status=status,
        actions=tuple(actions),
        note=note,
        code=code_actions[0] if code_actions else "",
        raw=text,
        decisions=tuple(decisions),
    )
