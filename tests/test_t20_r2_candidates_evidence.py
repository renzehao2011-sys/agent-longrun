"""T20 candidate real cases derived from T15 R2 baseline."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t20-r2-candidates"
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


def test_t20_r2_candidates_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads(
        (EVIDENCE / "result-pilot-2x.json").read_text(encoding="utf-8"))
    assert len(result["trials"]) == 4
    assert len(result["cases"]) == 2
    assert all(t["action"] == "PROCEED" for t in result["trials"])
    assert result["metrics"]["完整匹配"] == [1, 4]
    script = (EVIDENCE / "script.py").read_text(encoding="utf-8")
    assert "gate_stdout='4 passed'" in script
    assert "gate_stdout='14 passed'" not in script
    assert "T2 expected 仍只有 `correctness`" in (
        EVIDENCE / "README.md").read_text(encoding="utf-8")
    for reviewer, exact in (("model", 6), ("auto", 5)):
        recheck = json.loads(
            (EVIDENCE / f"result-{reviewer}-6x.json").read_text(
                encoding="utf-8"))
        assert recheck["reviewer"] == reviewer
        assert recheck["repeats"] == 6
        assert len(recheck["trials"]) == 12
        assert all(t["action"] == "PROCEED" for t in recheck["trials"])
        assert recheck["metrics"]["完整匹配"] == [exact, 12]
