"""Own system-prompt builder.

The default ``v_lean`` system is frozen byte-for-byte (686 bytes).  The text
comes from this repository's ``protocol/v1.yaml`` copy, not from vendor.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PROTOCOL_PATH = ROOT / "protocol" / "v1.yaml"
DEFAULT_SLOT = "v_lean"
DEFAULT_EXECUTOR_SLOT = "executor_role"

EXECUTOR_SYSTEM = """# T15 EXECUTOR
执行 user 消息中的当前任务，并严格遵守其中的输出协议。
只输出所要求的文件/diff/协议内容；不要聊天，不要自称测试通过。
先验证再结论；没有验证不宣布完成。只改当前任务范围，不扩展。
"""

#: system section order; kept identical to the frozen reference for v_lean,
#: and still available for older slots as reference text.
SECTIONS: tuple[str, ...] = ("control_law", "slot", "envelope", "tools", "context_pack")
_SECTION_TITLE = {
    "envelope": "# ENVELOPE",
    "tools": "# TOOLS",
    "context_pack": "# CONTEXT PACK",
}

FORBIDDEN = (
    re.compile(r"\d{4}-\d{2}-\d{2}"),
    re.compile(r"\d{2}:\d{2}:\d{2}"),
    re.compile(r"(?<![0-9a-f])[0-9a-f]{32,}"),
    re.compile(r"/root/|/home/|/storage/|/Users/|[A-Za-z]:\\\\"),
    re.compile(r"sk-[A-Za-z0-9]"),
    re.compile(r"request_id"),
)

_cache: dict[str, tuple[int, dict]] = {}


def load_protocol(path: pathlib.Path | str | None = None) -> dict:
    """Parse the local protocol YAML (cached by file stamp)."""
    p = pathlib.Path(path) if path else PROTOCOL_PATH
    key = str(p)
    stamp = p.stat().st_mtime_ns
    hit = _cache.get(key)
    if hit and hit[0] == stamp:
        return hit[1]
    with p.open("r", encoding="utf-8") as handle:
        proto = yaml.safe_load(handle)
    _cache[key] = (stamp, proto)
    return proto


def slots() -> tuple[str, ...]:
    return tuple(load_protocol()["slots"]["order"])


def _sorted_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def render_tools(proto: dict) -> str:
    tools = proto.get("tools", {})
    lines = []
    for name in sorted(tools):
        spec = tools[name]
        args = spec.get("args", {})
        lines.append(f"- {name}: {spec.get('desc_cn', '')} args={_sorted_json(args)}")
    return "\n".join(lines)


_REPORT_KEYS = {"scope", "function", "boundary", "cost"}


def render_envelope_spec(proto: dict) -> str:
    """Render the legacy envelope section for non-default reference slots.

    The new core output protocol is described by ``core.protocol.PROTOCOL_HINT``
    and only the default ``v_lean`` slot is accepted by the core executor; this
    function exists solely so non-default slot bytes stay reproducible.
    """
    env = proto["envelope"]
    fields = " ".join(
        f"{k}({w})" for k, w in env["meta_fields"] if k not in _REPORT_KEYS
    )
    tpl = env.get("literal_template", "").rstrip()
    return (
        "输出必须是三区信封，顺序固定：META / DELTA / NOTE。\n"
        "逐字照抄下面模板的行结构：一行一个字段，行首字段名+冒号，不许把多字段合并成一行，不许改顺序。\n"
        f"{tpl}\n"
        f"META 字段与宽度：{fields}\n"
        f"NOTE 硬上限 {env['note_limit']} 字，可为空。\n"
        "DELTA 只发增量与新沉淀口径，形式："
        + "; ".join(env["delta_forms"])
        + "。\n"
        + env.get("action_channel_rule", "")
        + "\n不发聊天记录，不复述历史。"
    )


def render_context_pack(proto: dict) -> str:
    cp = proto.get("context_pack") or {}
    blocks = []
    for title, key in (
        ("PROJECT FACTS", "project_facts"),
        ("CALIBERS", "calibers"),
        ("ACCEPT GRAMMAR", "accept_grammar"),
        ("REVIEW TASTE", "review_taste"),
    ):
        items = cp.get(key) or []
        if items:
            blocks.append(f"# {title}\n" + "\n".join(f"- {x}" for x in items))
    return "\n".join(blocks)


def _default_sections(slot: str, proto: dict) -> list[str]:
    out = ["control_law", "slot"]
    if slot in (proto["slots"].get("carries_envelope") or []):
        out += ["envelope", "tools"]
    if slot in (proto["slots"].get("carries_context") or []):
        out += ["context_pack"]
    return out


def assert_prefix_safe(text: str) -> None:
    for pat in FORBIDDEN:
        match = pat.search(text)
        if match:
            raise AssertionError(
                f"prefix poison: {pat.pattern} matched {match.group(0)!r}"
            )


def build_system(
    slot: str = DEFAULT_SLOT,
    protocol: dict | None = None,
    *,
    sections: tuple[str, ...] | list[str] | None = None,
    overrides: dict | None = None,
) -> bytes:
    """Build the system prompt bytes.

    ``slot="v_lean"`` with no overrides is the frozen default used by the new
    core executor.  The function otherwise mirrors the reference builder so
    legacy slot bytes remain reproducible while vendor is still present.
    """
    proto = protocol or load_protocol()
    available = tuple(proto["slots"]["order"])
    if slot not in available:
        raise ValueError(f"unknown slot: {slot}")
    ov = overrides or {}
    unknown = set(ov) - set(SECTIONS)
    if unknown:
        raise ValueError(f"unknown section override: {sorted(unknown)}")
    chosen = _default_sections(slot, proto) if sections is None else list(sections)
    bad = set(chosen) - set(SECTIONS)
    if bad:
        raise ValueError(f"unknown section: {sorted(bad)}")

    parts: list[str] = []
    for sec in SECTIONS:
        if sec not in chosen:
            continue
        if sec == "control_law":
            parts += [
                "# CONTROL LAW",
                ov.get("control_law", proto["control_law"]).rstrip(),
            ]
        elif sec == "slot":
            body = ov.get("slot", proto["slots"][slot])
            parts += [f"# SYSTEM SLOT: {slot}", body.rstrip()]
        elif sec == "context_pack":
            pack = ov.get("context_pack") or render_context_pack(proto)
            if pack:
                parts += [_SECTION_TITLE[sec], pack]
        else:
            rendered = ov.get(sec)
            if rendered is None:
                rendered = (
                    render_envelope_spec(proto)
                    if sec == "envelope"
                    else render_tools(proto)
                )
            parts += [_SECTION_TITLE[sec], rendered]
    text = "\n".join(parts).rstrip() + "\n"
    assert_prefix_safe(text)
    return text.encode("utf-8")


def system_sha(slot: str = DEFAULT_SLOT, protocol: dict | None = None) -> str:
    return hashlib.sha256(build_system(slot, protocol)).hexdigest()


def build_executor_system() -> bytes:
    """Role-scoped system for the T15 executor.

    This replaces the legacy ``v_lean`` protocol slot for the production
    executor.  Format and verification rules live in the user-side protocol
    hint and code; the system only states the role boundary.  The frozen
    ``v_lean`` slot remains available for reproduction/AB via ``slot=``.
    """
    assert_prefix_safe(EXECUTOR_SYSTEM)
    return EXECUTOR_SYSTEM.encode("utf-8")
