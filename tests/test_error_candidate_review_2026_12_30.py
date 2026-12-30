"""2026-12-30 error-candidate packet: prepared, awaiting independent/human review."""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKET = ROOT / "acceptance" / "error-candidates-review-2026-12-30"
SOURCE = ROOT / "acceptance" / "t15-stability-fixes-2026-12-30"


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


def _check_manifest(root: pathlib.Path) -> None:
    listed = {}
    for line in (root / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(root)
    for rel, digest in listed.items():
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == digest


def test_error_candidate_review_packet_is_pending():
    _check_manifest(PACKET)
    _check_manifest(SOURCE)
    index = json.loads((PACKET / "candidates.json").read_text(encoding="utf-8"))
    assert index["merge_approved"] is True
    assert index["status"] == "merged"
    review = index["independent_review"]
    human = index["human_approval"]
    assert review["verdict"] == "APPROVE"
    assert review["reviewer"] != index["author"]
    assert review["evidence"]
    assert human["approver"] != review["reviewer"]
    assert index["merged_error_dataset_commit"].startswith("6b84ce2")
    assert index["pinned_error_dataset_commit"].startswith("6ccc663")
    assert len(index["candidates"]) == 7
    ids = [item["proposed_error_id"] for item in index["candidates"]]
    assert ids == [f"ERR-{n:03d}" for n in range(62, 69)]
    for item in index["candidates"]:
        candidate = PACKET / item["candidate_file"]
        source = ROOT / item["candidate_source"]
        proposed = PACKET / item["proposed_entry"]
        assert candidate.is_file() and proposed.is_file() and source.is_file()
        assert candidate.read_bytes() == source.read_bytes()
        text = proposed.read_text(encoding="utf-8")
        for section in ("## 现象", "## 根因", "## 预防", "## 解决", "## 现场"):
            assert section in text
        assert "pap-longrun / 执行与验收" in text
        for rel in item["evidence"]:
            assert (ROOT / rel).exists(), rel


def test_error_candidate_review_packet_is_marked_merged():
    index = json.loads((PACKET / "candidates.json").read_text(encoding="utf-8"))
    assert index["merged_date"] == "2026-12-31"
    # 7 proposed entries remain in the packet as the merge snapshot.
    assert len(list((PACKET / "proposed").glob("ERR-*.md"))) == 7
