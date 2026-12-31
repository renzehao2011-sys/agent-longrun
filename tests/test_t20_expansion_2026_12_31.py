"""T20 expansion: 20-case main corpus and two pre-fix finding candidates."""
from __future__ import annotations

import hashlib
import json
import pathlib

from review_qfp import build_cases


PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t20-expansion-2026-12-31"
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


def test_expansion_candidate_packet_has_pre_fix_snapshots():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    script = (PACKET / "script.py").read_text(encoding="utf-8")
    assert "real_core_llm_long_run_robustness" in script
    assert "real_protocol_fenced_header_parser" in script
    assert "gate_stdout='7 passed'" in script
    assert "gate_stdout='20 passed'" in script
    # The two candidates were confirmed as correctness/blocker on 2026-12-31
    # and are now part of the 21-case main corpus (R2 T2 removed as ambiguous).
    cases = {case.id: case for case in build_cases()}
    assert len(cases) == 21
    for case_id in (
        "real_core_llm_long_run_robustness",
        "real_protocol_fenced_header_parser",
    ):
        assert cases[case_id].expected_severities == (
            ("correctness", "blocker"),)
    for name in (
        "README.md",
        "sources/core_llm.py.txt",
        "sources/core_protocol.py.txt",
        "tests/test_core_llm.py.txt",
        "tests/test_core_protocol.py.txt",
    ):
        assert (PACKET / name).is_file()
    for name in ("result-main-auto-3x.json", "result-main-model-3x.json"):
        result = json.loads((PACKET / name).read_text(encoding="utf-8"))
        assert result["trials"] == 60
    for name in (
        "result-candidates-auto-3x.json",
        "result-candidates-model-3x.json",
    ):
        result = json.loads((PACKET / name).read_text(encoding="utf-8"))
        assert result["repeats"] == 3 and len(result["trials"]) == 6
    for name in (
        "result-main22-auto-3x.json",
        "result-main22-model-3x.json",
    ):
        result = json.loads((PACKET / name).read_text(encoding="utf-8"))
        assert result["trials"] == 66
    assert (PACKET / "run-main22-auto-failed1.log").is_file()
