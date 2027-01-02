"""Own wire protocol for the agent-longrun executor.

The format keeps the three zones (META / DELTA / NOTE) that the default
``v_lean`` system expects from a caller-supplied hint, but drops the old seven
self-reported META fields.  Only the fields the executor actually consumes are
part of the protocol.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

STATUSES = ("ok", "partial", "fail", "need")
NOTE_LIMIT = 120

_HEADER_RE = re.compile(r"^===\s*(META|DELTA|NOTE)\s*===\s*$")
_FENCE_RE = re.compile(r"^\s*```")
_BLOCK_RE = re.compile(r"^```[^\n]*\n(.*?)^```\s*$", re.S | re.M)
_ACTION_RE = re.compile(r"^\s*-\s*(need|mut|replace):\s*(.*?)\s*$")
_MUT_SET_RE = re.compile(r"^(\S+)#(\S+)\s+set\s+(.+)$")
_ACTION_CHANNEL_RE = re.compile(
    r"<tool_call>|\"name\"\s*:\s*\"(observe|act|verify)\"")


class ProtocolError(ValueError):
    """A model response did not satisfy the own protocol."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Observe:
    target: str


@dataclass(frozen=True)
class Replace:
    path: str


@dataclass(frozen=True)
class Mutate:
    path: str
    # function name (Mutate kind="function"/"docstring") or pointer (json)
    target: str
    kind: str = "function"  # function | docstring | json
    value: Any = None


@dataclass(frozen=True)
class Response:
    status: str
    actions: tuple[Observe | Replace | Mutate, ...]
    note: str
    code: str
    raw: str
    decisions: tuple[dict[str, Any], ...] = ()


PROTOCOL_HINT = """

# 输出格式（必须遵守）
每轮只输出一个三区信封，顺序固定 META / DELTA / NOTE；代码块放在 NOTE 之后（不算 NOTE 内容）。
=== META ===
s: ok
=== DELTA ===
- mut: <path>#/<func>
=== NOTE ===
<=120 chars, may be empty
可用 DELTA 行：
- need: observe <path>
- mut: <path>#/<func>             代码块放该函数的完整源码
- mut: <path>#/<name>             若 <name> 是文件中已存在的模块级常量/变量，代码块放完整赋值语句
- mut: <path>#/<func>.__doc__     代码块放 docstring 文本
- mut: <path>#/<json-pointer> set <json>
- replace: <path>                 代码块放完整文件（超过 150 行的 .py 禁止，改用函数级 mut）
- decision: <json object>         可选：记录影响后续/验收/范围的 DecisionRecord
  （必填 id/title/question/options/recommendation；options 至少 2 个，含 id/summary）
一轮只放一个需要代码块的动作；不要输出 tool_call 或函数调用标记；路径逐字照抄任务给出的路径，
不要自己拼；verify 由执行体跑测试，不要自称 PASS。s 取 ok|partial|fail|need；
ok/partial 必须有行动；need/fail 可无行动。
"""


def extract_code(text: str) -> str:
    """Return the largest fenced block, preferring one containing a def/class."""
    blocks = _BLOCK_RE.findall(text)
    if not blocks:
        return ""
    good = [b for b in blocks if re.search(r"^(def |class )", b, re.M)]
    return max(good or blocks, key=len)


def split_zones(text: str) -> dict[str, str]:
    """Split a response into META/DELTA/NOTE; NOTE stops at the first fence.

    A code block after NOTE is an appendix to the action, not NOTE text.
    """
    zones: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []
    for line in text.splitlines():
        match = _HEADER_RE.match(line.strip())
        if match:
            zone = match.group(1)
            if zone == current:
                # Models occasionally repeat the current zone header; keep
                # the buffered content in that zone instead of starting over.
                continue
            if current is not None:
                zones[current] = "\n".join(buffer)
            current, buffer = zone, []
        elif current == "NOTE" and _FENCE_RE.match(line):
            zones[current] = "\n".join(buffer)
            current, buffer = None, []
            break
        elif current is not None:
            buffer.append(line)
    if current is not None:
        zones[current] = "\n".join(buffer)
    return zones


def _parse_meta(body: str) -> str:
    status = ""
    for line in body.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        if key.strip() == "s":
            status = value.strip().lower()
    if status not in STATUSES:
        raise ProtocolError(
            "E_UNPARSABLE",
            f"META 缺少合法 s 行（应为 {'|'.join(STATUSES)}）",
        )
    return status


def _parse_actions(body: str, raw: str) -> tuple[list[Observe | Replace | Mutate], bool]:
    actions: list[Observe | Replace | Mutate] = []
    saw_unknown = False
    for line in body.splitlines():
        if not line.strip():
            continue
        match = _ACTION_RE.match(line)
        if match is None:
            if line.lstrip().startswith("- "):
                saw_unknown = True
            continue
        kind, rest = match.group(1), match.group(2).strip()
        if kind == "need":
            if not rest.startswith("observe "):
                raise ProtocolError("E_BAD_MUT", f"need 只支持 observe：{line.strip()!r}")
            target = rest[len("observe "):].strip()
            if not target:
                raise ProtocolError("E_BAD_MUT", "need: observe 缺少路径")
            actions.append(Observe(target))
            continue
        if kind == "replace":
            if not rest:
                raise ProtocolError("E_BAD_MUT", "replace 缺少路径")
            actions.append(Replace(rest))
            continue
        # mut
        set_match = _MUT_SET_RE.match(rest)
        if set_match:
            path, pointer, json_text = set_match.groups()
            if not path.endswith((".json", ".yaml", ".yml")):
                raise ProtocolError(
                    "E_BAD_MUT",
                    f"mut set 只支持 .json/.yaml/.yml 配置：{path}",
                )
            try:
                value = json.loads(json_text)
            except json.JSONDecodeError as exc:
                raise ProtocolError("E_BAD_MUT", f"mut set 的 JSON 不合法：{exc.msg}") from exc
            actions.append(Mutate(path, pointer, kind="json", value=value))
            continue
        if "#" not in rest:
            raise ProtocolError("E_BAD_MUT", f"mut 行缺少 #/<目标>：{line.strip()!r}")
        path, pointer = rest.split("#", 1)
        path = path.strip()
        pointer = pointer.strip()
        if not path.endswith(".py"):
            raise ProtocolError(
                "E_BAD_MUT",
                f"mut 只支持 .py#/<func> 或配置 pointer set：{path}",
            )
        name = pointer.lstrip("/")
        if not name:
            raise ProtocolError("E_BAD_MUT", "mut 缺少函数名")
        if name.endswith(".__doc__"):
            actions.append(Mutate(path, name[:-8], kind="docstring"))
        else:
            actions.append(Mutate(path, name, kind="function"))
    return actions, saw_unknown


def _parse_decisions(body: str) -> tuple[dict[str, Any], ...]:
    decisions: list[dict[str, Any]] = []
    for line in body.splitlines():
        match = re.match(r"^\s*-\s*decision:\s*(.+?)\s*$", line)
        if match is None:
            continue
        try:
            value = json.loads(match.group(1))
        except json.JSONDecodeError as exc:
            raise ProtocolError(
                "E_BAD_DECISION", f"decision JSON 不合法：{exc.msg}") from exc
        if not isinstance(value, dict):
            raise ProtocolError(
                "E_BAD_DECISION", "decision 必须是 JSON 对象")
        decisions.append(value)
    return tuple(decisions)


def parse_response(text: str) -> Response:
    """Parse one model reply; raise ProtocolError with a stable code."""
    if not isinstance(text, str) or not text.strip():
        raise ProtocolError("E_UNPARSABLE", "模型输出为空")

    headers: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADER_RE.match(line.strip())
        if match:
            headers.append(match.group(1))
    collapsed: list[str] = []
    for header in headers:
        if not collapsed or collapsed[-1] != header:
            collapsed.append(header)
    if collapsed != ["META", "DELTA", "NOTE"]:
        if _ACTION_CHANNEL_RE.search(text):
            raise ProtocolError("E_ACTION_CHANNEL", "模型输出 tool_call/函数调用标记；禁止工具通道")
        raise ProtocolError(
            "E_UNPARSABLE",
            f"分区顺序应为 META/DELTA/NOTE，实为 {headers or '缺失'}",
        )

    zones = split_zones(text)
    status = _parse_meta(zones.get("META", ""))
    actions, _ = _parse_actions(zones.get("DELTA", ""), text)
    decisions = _parse_decisions(zones.get("DELTA", ""))
    note = " ".join(zones.get("NOTE", "").split())
    if len(note) > NOTE_LIMIT:
        raise ProtocolError("E_UNPARSABLE", f"NOTE 超 {NOTE_LIMIT} 字")
    code = extract_code(text)

    code_actions = [
        action
        for action in actions
        if isinstance(action, Replace)
        or (isinstance(action, Mutate) and action.kind in ("function", "docstring"))
    ]
    if len(code_actions) > 1:
        raise ProtocolError("E_BAD_MUT", "一轮只能有一个需要代码块的动作")
    if code and not code_actions:
        raise ProtocolError("E_BAD_MUT", "代码块缺少对应的 DELTA mut/replace 行")
    if not actions and not code and status in ("ok", "partial"):
        raise ProtocolError("E_EMPTY_DELTA", "s=ok/partial 但没有 DELTA 行动")

    return Response(
        status=status, actions=tuple(actions), note=note, code=code,
        raw=text, decisions=decisions)


def build_response(
    *,
    status: str = "ok",
    actions: list[str] | tuple[str, ...] | str = (),
    note: str = "",
    code: str | None = None,
) -> str:
    """Build a protocol-valid response (used by tests and the offline stub)."""
    if isinstance(actions, str):
        action_lines = [actions]
    else:
        action_lines = list(actions)
    lines = ["=== META ===", f"s: {status}", "=== DELTA ==="]
    lines.extend(action_lines)
    lines.append("=== NOTE ===")
    lines.append(note)
    if code is not None:
        lines.append("```python")
        lines.append(code.rstrip("\n"))
        lines.append("```")
    return "\n".join(lines) + "\n"
