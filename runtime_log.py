"""Append-only runtime event log for T15/T19/O4 auditing.

The log is a lightweight JSONL index over existing evidence files:
``reviews/*.json``, ``source.history/*.json``, ``cost.jsonl`` and
``plan.events.jsonl`` remain the primary artifacts.  Each entry records one
round-level event (executor artifact delta, gate run, review run) with a
bounded/sanitized payload so later checks can correlate what happened without
replaying the whole run.  Large outputs, source contents and secrets are never
copied verbatim.

The log is enabled by default in ``T15Driver``.  It is fail-soft for the run:
write errors are captured in ``RuntimeLog.error`` instead of aborting
execution, but callers can inspect ``events()`` in tests or tools.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

RUNTIME_LOG_FILE = "runtime.events.jsonl"
RUNTIME_LOG_PROTOCOL = "runtime-log-v1"
MAX_STRING_CHARS = 1200
MAX_TAIL_CHARS = 1000
MAX_LIST_ITEMS = 200

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?key|secret|password|passwd|"
        r"token)\b\s*[:=]\s*['\"]?[^\s'\",}]+['\"]?"),
    re.compile(
        r"(?i)\b(?:AGENT_LONGRUN_API_KEY|PAP_API_KEY)\s*[:=]\s*\S+"),
)


def _redact(text: str) -> tuple[str, int]:
    count = 0
    for pattern in _SECRET_PATTERNS:
        text, n = pattern.subn("[REDACTED]", text)
        count += n
    return text, count


def _sanitize(value: Any, *, depth: int = 0) -> tuple[Any, int]:
    if depth > 6:
        return "<depth-limit>", 0
    if isinstance(value, str):
        clean, count = _redact(value)
        if len(clean) > MAX_STRING_CHARS:
            clean = clean[:MAX_STRING_CHARS] + "…"
        return clean, count
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        total = 0
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_LIST_ITEMS:
                out["…"] = f"<{len(value) - MAX_LIST_ITEMS} more keys>"
                break
            clean_key, key_count = _sanitize(str(key), depth=depth + 1)
            clean_item, item_count = _sanitize(item, depth=depth + 1)
            out[str(clean_key)] = clean_item
            total += key_count + item_count
        return out, total
    if isinstance(value, (list, tuple)):
        out = []
        total = 0
        for index, item in enumerate(value):
            if index >= MAX_LIST_ITEMS:
                out.append(f"<{len(value) - MAX_LIST_ITEMS} more items>")
                break
            clean_item, item_count = _sanitize(item, depth=depth + 1)
            out.append(clean_item)
            total += item_count
        return out, total
    if value is None or isinstance(value, (bool, int, float)):
        return value, 0
    return _sanitize(str(value), depth=depth + 1)


def _tail(value: Any, limit: int = MAX_TAIL_CHARS) -> str:
    text = "" if value is None else str(value)
    if len(text) > limit:
        text = "…" + text[-limit:]
    return text


def gate_payload(layer_result: Any, *, source: str = "",
                 changed_paths: Sequence[str] = ()) -> dict[str, Any]:
    """Serialize one LayerResult without copying whole outputs."""
    results = []
    for item in (getattr(layer_result, "results", ()) or ()):
        results.append({
            "name": getattr(item, "name", ""),
            "command": list(getattr(item, "command", ()) or ()),
            "scope": list(getattr(item, "scope", ()) or ()),
            "cost": getattr(item, "cost", ""),
            "side_effect": bool(getattr(item, "side_effect", False)),
            "passed": bool(getattr(item, "passed", False)),
            "status": getattr(item, "status", ""),
            "exit_code": getattr(item, "exit_code", None),
            "elapsed_ms": getattr(item, "elapsed_ms", None),
            "commit": getattr(item, "commit", ""),
            "env": getattr(item, "env", {}),
            "stdout_tail": _tail(getattr(item, "stdout_tail", "")),
            "stderr_tail": _tail(getattr(item, "stderr_tail", "")),
            "error": getattr(item, "error", ""),
        })
    return {
        "source": source,
        "layer": getattr(layer_result, "layer", ""),
        "requires_review": bool(
            getattr(layer_result, "requires_review", False)),
        "passed": bool(getattr(layer_result, "passed", False)),
        "required_missing": bool(
            getattr(layer_result, "required_missing", False)),
        "no_matching_gates": len(results) == 0,
        "gate_count": len(results),
        "results": results,
        "changed_paths": list(changed_paths),
    }


def review_payload(report: Mapping[str, Any] | None = None, *,
                   request: Any = None, archive_path: str = "",
                   ok: bool = True, error: str = "",
                   source: str = "checkpoint_review") -> dict[str, Any]:
    """Serialize one review outcome; full report remains in reviews/*.json."""
    data: dict[str, Any] = {
        "source": source,
        "ok": bool(ok),
        "error": error,
        "archive_path": archive_path,
    }
    if request is not None:
        data["request"] = {
            "node_id": getattr(request, "node_id", ""),
            "node_kind": getattr(request, "node_kind", ""),
            "plan_revision": getattr(request, "plan_revision", None),
            "layer": getattr(request, "layer", ""),
            "trigger": getattr(request, "trigger", ""),
            "changed_paths": list(
                getattr(request, "changed_paths", ()) or ()),
            "evidence_paths": list(
                getattr(request, "evidence_paths", ()) or ()),
            "context_paths": list(
                getattr(request, "context_paths", ()) or ()),
        }
    if report is not None:
        gate = report.get("gate") if isinstance(report.get("gate"), Mapping) else {}
        data.update({
            "review_id": report.get("review_id"),
            "verdict": report.get("verdict"),
            "reviewer": report.get("reviewer") or {},
            "node": report.get("node") or {},
            "gate_status": gate.get("status"),
            "gate_evidence_refs": gate.get("evidence_refs") or [],
            "human_required": report.get("human_required"),
            "summary": report.get("summary", ""),
            "findings": report.get("findings") or [],
            "assumption_check": report.get("assumption_check") or [],
            "not_reviewed": report.get("not_reviewed") or [],
            "unverified": report.get("unverified") or [],
            "preserve_count": len(report.get("preserve") or ()),
            "artifacts_count": len(report.get("artifacts") or ()),
        })
    return data


def artifact_delta(outcome: Any, root: str | pathlib.Path, *,
                   source_history: str = "") -> dict[str, Any]:
    """Build the per-round changed/added/deleted artifact list.

    Only paths, change kinds and sha256 digests are logged; file contents stay
    in source.history / the target repository.
    """
    root = pathlib.Path(root)
    pre = {
        rel: value for rel, value in
        (getattr(outcome, "pre_images", ()) or ())
    }
    post = {
        rel: value for rel, value in
        (getattr(outcome, "post_images", ()) or ())
    }
    changed = tuple(getattr(outcome, "changed_paths", ()) or ())
    if changed:
        paths = list(dict.fromkeys(changed))
    else:
        paths = list(dict.fromkeys((*pre.keys(), *post.keys())))
    files = []
    for rel in paths:
        has_pre = rel in pre
        has_post = rel in post
        pre_value = pre.get(rel)
        post_value = post.get(rel)
        if not has_pre and not has_post:
            change = "changed"
        elif not has_pre or pre_value is None and post_value is not None:
            change = "added"
        elif not has_post or post_value is None and pre_value is not None:
            change = "deleted"
        else:
            change = "modified"
        entry: dict[str, Any] = {"path": rel, "change": change}
        if isinstance(pre_value, (bytes, bytearray)):
            entry["pre_sha256"] = hashlib.sha256(pre_value).hexdigest()
        if isinstance(post_value, (bytes, bytearray)):
            entry["post_sha256"] = hashlib.sha256(post_value).hexdigest()
        files.append(entry)
    return {
        "source": "executor",
        "ok": bool(getattr(outcome, "ok", False)),
        "aborted": str(getattr(outcome, "aborted", "") or ""),
        "changed_paths": list(changed),
        "has_images": bool(pre or post),
        "files": files,
        "added": [item["path"] for item in files if item["change"] == "added"],
        "modified": [
            item["path"] for item in files if item["change"] == "modified"],
        "deleted": [
            item["path"] for item in files if item["change"] == "deleted"],
        "evidence": list(getattr(outcome, "evidence", ()) or ()),
        "note": str(getattr(outcome, "note", "") or ""),
        "tokens_used": int(getattr(outcome, "tokens_used", 0) or 0),
        "source_history": source_history,
    }


class RuntimeLog:
    """Append-only JSONL writer; fail-soft for execution."""

    def __init__(self, root: str | pathlib.Path, *,
                 filename: str = RUNTIME_LOG_FILE,
                 enabled: bool = True,
                 run_id: str | None = None) -> None:
        self.root = pathlib.Path(root)
        self.path = self.root / filename
        self.enabled = bool(enabled)
        self.run_id = run_id or ""
        self.error = ""
        self._seq: int | None = None

    def _resolve_run_id(self) -> str:
        if self.run_id:
            return self.run_id
        marker = self.root / "cost.run"
        if marker.is_file():
            try:
                return marker.read_text(encoding="utf-8").strip()
            except OSError:
                return ""
        return ""

    def _next_seq(self) -> int:
        if self._seq is None:
            count = 0
            if self.path.is_file():
                try:
                    with self.path.open(encoding="utf-8") as handle:
                        for line in handle:
                            if line.strip():
                                count += 1
                except OSError:
                    count = 0
            self._seq = count
        self._seq += 1
        return self._seq

    def event(self, kind: str, data: Mapping[str, Any] | None = None, *,
              round: int | None = None, plan_revision: int | None = None,
              task_id: str = "", source: str = "") -> dict[str, Any] | None:
        if not self.enabled:
            return None
        clean_data, redactions = _sanitize(dict(data or {}))
        entry = {
            "protocol": RUNTIME_LOG_PROTOCOL,
            "seq": self._next_seq(),
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "run_id": self._resolve_run_id(),
            "event": kind,
            "round": round,
            "plan_revision": plan_revision,
            "task_id": task_id,
            "source": source,
            "data": clean_data,
        }
        if redactions:
            entry["redactions"] = redactions
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(
                    entry, ensure_ascii=False, default=str) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            return None
        return entry

    def events(self) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        out: list[dict[str, Any]] = []
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        for line in lines:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict) and item.get("protocol") == RUNTIME_LOG_PROTOCOL:
                out.append(item)
        return out
