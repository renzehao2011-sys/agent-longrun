"""Retained old gate 7 idea: handoff notes must keep required fields."""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQUIRED = ("step", "progress", "decision", "why", "pitfall", "constraint")


def test_todo_handoff_comments_have_required_fields():
    text = (ROOT / "docs" / "TODO.md").read_text(encoding="utf-8")
    comments = re.findall(r"<!--\s*handoff(.*?)-->", text, re.S)
    assert comments, "docs/TODO.md has no handoff comments"
    for index, body in enumerate(comments, 1):
        fields: dict[str, list[str]] = {}
        for line in body.splitlines():
            match = re.match(r"^[ \t]*([a-z]+):[ \t]*(.*)$", line)
            if not match:
                continue
            fields.setdefault(match.group(1), []).append(
                match.group(2).strip())
        for key in REQUIRED:
            values = [value for value in fields.get(key, []) if value]
            assert values, f"handoff #{index} missing or empty field: {key}"
