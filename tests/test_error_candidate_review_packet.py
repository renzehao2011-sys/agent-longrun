"""O5 error-candidate review packet: four candidates, reviewed and merged."""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKET = ROOT / "acceptance" / "error-candidates-review-2026-12-27"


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


def test_error_candidate_review_packet_is_complete_and_merged():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    index = json.loads((PACKET / "candidates.json").read_text(encoding="utf-8"))
    assert index["merge_approved"] is True
    assert index["status"] == "merged"
    assert index["merged_error_dataset_commit"]
    review = index["independent_review"]
    assert review["verdict"] == "APPROVE"
    assert review["reviewer"] and review["reviewer"] != index["author"]
    assert review["evidence"]
    human = index["human_approval"]
    assert human["approver"] and human["approver"] != review["reviewer"]
    assert len(index["candidates"]) == 4
    for item in index["candidates"]:
        assert item["proposed_error_id"] in {
            "ERR-056", "ERR-057", "ERR-058", "ERR-059",
        }
        assert (PACKET / item["candidate_file"]).is_file()
        assert (PACKET / item["proposed_entry"]).is_file()
        source = ROOT / item["candidate_source"]
        assert source.is_file()
        assert source.read_bytes() == (
            PACKET / item["candidate_file"]).read_bytes()


def test_t15_f9_review_packet_is_complete_and_merged():
    packet = ROOT / "acceptance" / "error-candidates-review-2026-12-27-t15-f9"
    listed = {}
    for line in (packet / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(packet)
    for rel, digest in listed.items():
        assert hashlib.sha256((packet / rel).read_bytes()).hexdigest() == digest
    index = json.loads((packet / "candidates.json").read_text(encoding="utf-8"))
    assert index["merge_approved"] is True
    assert index["status"] == "merged"
    assert index["merged_error_dataset_commit"]
    review = index["independent_review"]
    assert review["verdict"] == "APPROVE"
    assert review["reviewer"] and review["reviewer"] != index["author"]
    assert review["evidence"]
    human = index["human_approval"]
    assert human["approver"] and human["approver"] != review["reviewer"]
    assert len(index["candidates"]) == 1
    item = index["candidates"][0]
    assert item["id"] == "T15-F9"
    assert item["proposed_error_id"] == "ERR-060"
    assert (packet / item["candidate_file"]).is_file()
    assert (packet / item["proposed_entry"]).is_file()
    source = ROOT / item["candidate_source"]
    assert source.read_bytes() == (
        packet / item["candidate_file"]).read_bytes()


def test_t15_f10_review_packet_is_complete_and_merged():
    packet = ROOT / "acceptance" / "error-candidates-review-2026-12-27-t15-f10"
    listed = {}
    for line in (packet / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(packet)
    for rel, digest in listed.items():
        assert hashlib.sha256((packet / rel).read_bytes()).hexdigest() == digest
    index = json.loads((packet / "candidates.json").read_text(encoding="utf-8"))
    assert index["merge_approved"] is True
    assert index["status"] == "merged"
    assert index["merged_error_dataset_commit"]
    review = index["independent_review"]
    assert review["verdict"] == "APPROVE"
    assert review["reviewer"] and review["reviewer"] != index["author"]
    assert review["evidence"]
    human = index["human_approval"]
    assert human["approver"] and human["approver"] != review["reviewer"]
    assert len(index["candidates"]) == 1
    item = index["candidates"][0]
    assert item["id"] == "T15-F10"
    assert item["proposed_error_id"] == "ERR-061"
    assert (packet / item["candidate_file"]).is_file()
    assert (packet / item["proposed_entry"]).is_file()
    source = ROOT / item["candidate_source"]
    assert source.read_bytes() == (
        packet / item["candidate_file"]).read_bytes()
