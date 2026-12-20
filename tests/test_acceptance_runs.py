"""Archived real-run fixtures: manifest integrity and initial workspace recreation."""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

RUNS = pathlib.Path(__file__).resolve().parent.parent / "acceptance" / "runs"


def test_archived_run_manifest_matches_files():
    lines = (RUNS / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    listed = {}
    for line in lines:
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    actual = {
        path.relative_to(RUNS).as_posix()
        for path in RUNS.rglob("*")
        if path.is_file() and path.name != "MANIFEST.sha256"
    }
    assert set(listed) == actual
    for rel, digest in listed.items():
        assert hashlib.sha256((RUNS / rel).read_bytes()).hexdigest() == digest, rel


def test_reproduce_initial_script_writes_initial_workspaces(tmp_path):
    expected = {
        "a": ("src/order.py", "tests/test_order.py"),
        "b": ("src/report.py", "tests/test_report.py"),
        "c": ("src/mod_3.py", "tests/test_mod_3.py"),
    }
    for kind, files in expected.items():
        target = tmp_path / kind
        subprocess.run(
            [sys.executable, str(RUNS / "reproduce_initial.py"), kind,
             str(target)],
            check=True,
        )
        for rel in files:
            assert (target / rel).is_file()
        assert (target / "task.txt").is_file()
        assert (target / "gates.yaml").is_file()
    assert "def clamp(x, lo, hi):\n    return x\n" in (
        tmp_path / "c" / "src" / "mod_1.py").read_text(encoding="utf-8")
    assert "safe_div(6, 2)" not in (
        tmp_path / "c" / "tests" / "test_mod_3.py").read_text(encoding="utf-8")
