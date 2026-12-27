"""Report-layer A/B/C/C-epistemic experiment evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "report-format-ab"
)


def _files(root: pathlib.Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != "MANIFEST.sha256"
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
        and path.suffix != ".pyc"
    }


def test_report_format_ab_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    rows = result["rows"]
    assert len(rows) == 16
    assert sum(1 for r in rows if r.get("parse_ok")) == 15
    for group in ("C_fields", "C_epistemic"):
        group_rows = [r for r in rows if r["group"] == group]
        assert len(group_rows) == 4
        assert all(r.get("parse_ok") for r in group_rows)
        assert all(r["evaluation"]["completeness"] == 1.0 for r in group_rows)
        assert all(r["evaluation"]["wrong_claims"] == 0 for r in group_rows)
    initial = json.loads(
        (EVIDENCE / "attempts" / "attempt1-single-test-status" /
         "result.json").read_text(encoding="utf-8"))
    assert len(initial["rows"]) == 16
