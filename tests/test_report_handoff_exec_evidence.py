"""Real code handoff evidence: executor continues from reports."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "report-handoff-exec"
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


def test_report_handoff_exec_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert len(result["rows"]) == 20
    assert all(r["executor_ok"] for r in result["rows"])
    assert all(r["all_tests_pass"] for r in result["rows"])
    assert all(r["done_files_unchanged"] for r in result["rows"])
