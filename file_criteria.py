"""Deterministic declarative file criteria with three-valued verdicts.

Supported criterion strings (DeerFlow-style, deliberately small):

    file:<relative-path> json-valid
    file:<relative-path> json-keys:["key-a","key-b"]
    file:<relative-path> markdown-headings:["Install","Usage"]

Verdicts are ``holds``, ``does not hold``, and ``UNVERIFIED``.  A readable
file whose content fails the rule is "does not hold"; missing, oversized,
non-UTF-8, unreadable, or out-of-root files are "UNVERIFIED" rather than
guessed as passing.  The evaluator does not claim to replace pytest or human
acceptance.
"""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Mapping

HOLDS = "holds"
DOES_NOT_HOLD = "does not hold"
UNVERIFIED = "UNVERIFIED"
MAX_FILE_BYTES = 1_000_000

_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
_PATH_RE = re.compile(r"^[^/\\].*$")


def _result(spec: str, path: str, kind: str, verdict: str, reason: str,
            details: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return {
        "spec": spec,
        "path": path,
        "kind": kind,
        "verdict": verdict,
        "reason": reason,
        "details": dict(details or {}),
    }


def parse_criterion(spec: str) -> tuple[str, str, list[str] | None]:
    """Return (relative path, kind, args) or raise ValueError."""
    raw = str(spec).strip()
    if not raw.startswith("file:"):
        raise ValueError("criterion must start with 'file:'")
    rest = raw[5:].strip()
    path_text, sep, kind_text = rest.partition(" ")
    if not sep or not path_text or not kind_text.strip():
        raise ValueError("criterion needs 'file:<path> <rule>'")
    path = path_text.strip()
    kind = kind_text.strip()
    if path.startswith("/") or "\\" in path or ".." in (
            part for part in path.split("/")):
        raise ValueError("criterion path must be relative and inside root")
    if kind == "json-valid":
        return path, "json-valid", None
    for prefix, name in (
            ("json-keys:", "json-keys"),
            ("markdown-headings:", "markdown-headings")):
        if kind.startswith(prefix):
            value_text = kind[len(prefix):].strip()
            try:
                value = json.loads(value_text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{name} args must be a JSON list: {exc.msg}")
            if (not isinstance(value, list) or not value
                    or any(not isinstance(item, str) or not item.strip()
                           for item in value)):
                raise ValueError(f"{name} args must be a non-empty string list")
            return path, name, [str(item) for item in value]
    raise ValueError(f"unsupported file criterion rule: {kind}")


def _read_criterion_file(root: pathlib.Path,
                         rel: str) -> tuple[str | None, str, dict[str, Any]]:
    root = root.resolve()
    target = (root / rel).resolve()
    if not target.is_relative_to(root):
        return None, "path is outside authorized root", {"path": rel}
    if not target.is_file():
        return None, "file is missing", {"path": rel}
    try:
        size = target.stat().st_size
        if size > MAX_FILE_BYTES:
            return None, (
                f"file too large: {size} > {MAX_FILE_BYTES} bytes"
            ), {"size": size, "limit": MAX_FILE_BYTES}
        data = target.read_bytes()
    except OSError as exc:
        return None, f"read failed: {exc}", {"path": rel}
    if len(data) != target.stat().st_size:
        return None, "incomplete read", {"path": rel}
    try:
        return data.decode("utf-8"), "", {"size": size}
    except UnicodeDecodeError as exc:
        return None, f"invalid UTF-8: {exc}", {"size": size}


def _normalize_heading(text: str) -> str:
    return re.sub(r"^\s*#{1,6}\s+", "", str(text)).strip()


def evaluate_criterion(root: str | pathlib.Path, spec: str) -> dict[str, Any]:
    root_path = pathlib.Path(root).expanduser().resolve()
    try:
        path, kind, args = parse_criterion(spec)
    except ValueError as exc:
        return _result(str(spec), "", "", UNVERIFIED, f"invalid criterion: {exc}")
    if not root_path.is_dir():
        return _result(str(spec), path, kind, UNVERIFIED,
                       "root is not a directory")
    text, error, details = _read_criterion_file(root_path, path)
    if text is None:
        return _result(str(spec), path, kind, UNVERIFIED, error, details)

    if kind == "json-valid":
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            return _result(str(spec), path, kind, DOES_NOT_HOLD,
                           f"invalid JSON: {exc.msg}")
        return _result(str(spec), path, kind, HOLDS,
                       "valid JSON", {"type": type(value).__name__})

    if kind == "json-keys":
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            return _result(str(spec), path, kind, DOES_NOT_HOLD,
                           f"invalid JSON: {exc.msg}")
        if not isinstance(value, dict):
            return _result(str(spec), path, kind, DOES_NOT_HOLD,
                           "JSON top level is not an object")
        missing = [key for key in (args or []) if key not in value]
        if missing:
            return _result(str(spec), path, kind, DOES_NOT_HOLD,
                           "missing JSON keys", {"missing": missing})
        return _result(str(spec), path, kind, HOLDS,
                       "all JSON keys present", {"keys": list(args or [])})

    headings = [
        _normalize_heading(match.group(1))
        for line in text.splitlines()
        if (match := _HEADING_RE.match(line))
    ]
    missing = [heading for heading in (args or [])
               if _normalize_heading(heading) not in headings]
    if missing:
        return _result(str(spec), path, kind, DOES_NOT_HOLD,
                       "missing Markdown headings", {"missing": missing})
    return _result(str(spec), path, kind, HOLDS,
                   "all Markdown headings present",
                   {"headings": list(args or [])})


def evaluate_all(root: str | pathlib.Path,
                 criteria: list[str] | tuple[str, ...]) -> list[dict[str, Any]]:
    return [evaluate_criterion(root, spec) for spec in criteria]


def combine_verdicts(results: list[Mapping[str, Any]]) -> str:
    if not results:
        return UNVERIFIED
    verdicts = [str(item.get("verdict", UNVERIFIED)) for item in results]
    if DOES_NOT_HOLD in verdicts:
        return DOES_NOT_HOLD
    if UNVERIFIED in verdicts:
        return UNVERIFIED
    return HOLDS
