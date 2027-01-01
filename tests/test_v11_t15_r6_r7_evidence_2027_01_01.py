"""V11-T15-R6/R7 controlled trigger evidence (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "v11-t15-r6-r7-2027-01-01"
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


def test_v11_t15_r6_r7_trigger_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))

    scope = data["r6_api_scope"]
    assert scope["review_trigger_fields"] == ["marked_done", "milestone_done"]
    assert scope["marked_done"] == ["marked_done"]
    assert scope["milestone_done"] == ["milestone"]
    assert scope["empty"] == []

    every = data["r6_every_step"]
    assert every["steps"] == ["ok", "ok"]
    assert every["executor_calls"] == ["T1", "T2"]
    assert every["review_files"] == 2
    assert [
        (item["node_id"], item["node_kind"], item["layer"], item["trigger"])
        for item in every["review_requests"]
    ] == [
        ("T1", "key_node", "step", "marked_done"),
        ("T2", "key_node", "step", "marked_done"),
    ]

    milestone = data["r6_milestone"]
    assert milestone["review_requests_after_first_step"] == []
    assert [
        (item["node_kind"], item["layer"], item["trigger"])
        for item in milestone["review_requests_after_second_step"]
    ] == [("milestone", "milestone", "milestone")]
    assert milestone["review_files"] == 1

    none = data["r6_no_reviewer"]
    assert none["steps"] == ["ok", "ok"]
    assert none["reviews_dir_exists"] is False

    mp = data["r7_milestone_done_progress"]
    assert mp["first_step"] == "ok"
    assert mp["packages_after_first_step"] == []
    progress = mp["packages"][0]
    assert progress["kind"] == "progress"
    assert progress["reason"] == "milestone done"
    assert progress["decisions"] == []
    assert progress["pending_not_due"] == ["D1"]
    assert mp["third_step"] == "idle"
    assert len(mp["packages_after_third_step"]) == 1
    assert mp["open_decision_status"] == [{"id": "D1", "status": "tentative"}]
    assert any(
        event["kind"] == "decision.progress_reviewed"
        and event["data"]["reason"] == "milestone done"
        for event in mp["decision_events"]
    )

    budget = data["r7_budget_exhausted_progress"]
    assert budget["first_step"] == "ok"
    package = budget["packages_after_first_step"][0]
    assert package["kind"] == "progress"
    assert package["reason"] == "budget exhausted"
    assert package["decisions"] == []
    assert package["pending_not_due"] == ["D1"]
    assert budget["second_step"] == "budget_exhausted"
    assert budget["second_step_reason"] == "rounds 1 >= 1"
    assert budget["packages"] == budget["packages_after_first_step"]
    assert budget["open_decision_status"] == [
        {"id": "D1", "status": "tentative"}]
    assert any(
        event["kind"] == "decision.progress_reviewed"
        and event["data"]["reason"] == "budget exhausted"
        for event in budget["decision_events"]
    )
