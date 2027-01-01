"""T20 21-case independent reviewer real-model evidence (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t20-21case-indep-2027-01-01"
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


def test_t20_21case_independent_reviewer_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))
    assert data["reviewer"] == "independent"
    assert data["trials"] == 63
    assert data["metrics"] == {
        "假阳性 (正常/假症状组被报)": [0, 36],
        "检出 (有缺陷的 case 全部命中)": [25, 27],
        "定位召回": [28, 30],
        "定位精确率": [28, 28],
        "正确部分保留率": [411, 411],
        "严重度匹配 (已标注 category)": [16, 18],
        "action 一致": [63, 63],
        "完整匹配": [61, 63],
    }
    failures = data["failures"]
    assert any(
        "real_c_mod3_before_test[r0]" in item and "test-evidence" in item
        for item in failures)
    assert any(
        "real_c_mod3_before_test[r1]" in item and "test-evidence" in item
        for item in failures)
    assert all("real_c_mod3_before_test" in item for item in failures)
    cost = data["cost"]["total"]
    assert cost["calls"] == 112
    assert cost["tokens_in"] == 446252
    assert cost["tokens_out"] == 148997
    assert cost["errors"] == 0
    assert cost["weighted_tokens"] == 7896102

    attempt1 = PACKET / "attempt1-truncation"
    assert (attempt1 / "run.log").read_text(encoding="utf-8").strip() == "exit=1"
    error = (attempt1 / "run.err").read_text(encoding="utf-8")
    assert "IndependentReviewerError" in error
    assert "no JSON object found" in error
    assert (attempt1 / "result.json").stat().st_size == 0
