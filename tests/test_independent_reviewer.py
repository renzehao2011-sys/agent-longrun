"""Independent-process read-only O4 reviewer."""
from __future__ import annotations

import json

import pytest

from checkpoint_review import ReviewRequest
from gate_adapter import GateResult, LayerResult
from independent_reviewer import (
    IndependentReviewerError,
    make_independent_reviewer,
)

REPORT = {
    "protocol": "checkpoint-review-v1",
    "review_id": "R1",
    "reviewer": {"model": "self-reported", "session": "self", "readonly": True},
    "node": {"id": "M1", "kind": "key_node", "plan_revision": 1},
    "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
    "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
    "findings": [],
    "preserve": [],
    "assumption_check": [],
    "not_reviewed": [],
    "unverified": [],
    "human_required": False,
    "verdict": "PROCEED",
    "summary": "ok",
}


def _repo(root):
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")


def _request(root, *, review_id="R1"):
    gate = LayerResult(
        layer="milestone", requires_review=False,
        results=(GateResult(
            name="pytest", command=("python3", "-m", "pytest", "-q"),
            scope=("**",), cost="low", side_effect=False, passed=True,
            status="pass", exit_code=0, elapsed_ms=0, commit="",
            env={}, stdout_tail="1 passed", stderr_tail=""),
        ),
    )
    return ReviewRequest(
        root=root, node_id="M1", node_kind="key_node",
        plan_revision=1, layer="milestone", trigger="marked_done",
        gate=gate, changed_paths=("src/a.py",), review_id=review_id,
    )


def _snapshot_files(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*") if path.is_file()
    }


def test_independent_reviewer_runs_in_child_and_attests_identity(tmp_path):
    root = tmp_path / "root"
    _repo(root)
    before = _snapshot_files(root)
    systems = []

    def call(system, user, budget):
        systems.append(system)
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "tokens_in": 11, "tokens_out": 7,
        }

    report = make_independent_reviewer(
        call=call, model="stub-independent", timeout_s=30)(_request(root))
    assert report["verdict"] == "PROCEED"
    assert report["reviewer"]["model"] == "stub-independent"
    assert report["reviewer"]["session"].startswith("independent-process:")
    assert report["reviewer"]["readonly"] is True
    assert report["review_id"] == "R1"
    assert systems and "独立只读审查者" in systems[0]
    assert _snapshot_files(root) == before
    assert not (root / "reviews").exists()


def test_independent_reviewer_tool_loop_is_read_only(tmp_path):
    root = tmp_path / "root"
    _repo(root)
    (root / "tests").mkdir()
    (root / "tests" / "test_a.py").write_text(
        "from pathlib import Path\n"
        "from src.a import f\n\n"
        "def test_f():\n"
        "    assert f() == 2\n"
        "    Path('marker.txt').write_text('worker-copy')\n",
        encoding="utf-8",
    )
    turns = {"n": 0}

    def call(system, user, budget):
        turns["n"] += 1
        if turns["n"] == 1:
            return {
                "text": '<tool_call>{"name":"run_check","arguments":'
                        '{"test":"tests/test_a.py"}}</tool_call>',
                "tokens_in": 20, "tokens_out": 8,
            }
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "tokens_in": 21, "tokens_out": 9,
        }

    report = make_independent_reviewer(
        call=call, timeout_s=60)(_request(root))
    assert report["verdict"] == "PROCEED"
    assert turns["n"] == 2
    assert not (root / "marker.txt").exists()
    assert not (root / ".pytest_cache").exists()


def test_independent_worker_rejects_path_escape_and_hides_secret(tmp_path):
    root = tmp_path / "root"
    _repo(root)
    (tmp_path / "secret.txt").write_text("TOP-SECRET", encoding="utf-8")
    prompts = []

    def call(system, user, budget):
        prompts.append(user)
        if len(prompts) == 1:
            return {
                "text": '<tool_call>{"name":"read_file","arguments":'
                        '{"path":"../secret.txt"}}</tool_call>'}
        return {"text": json.dumps(REPORT, ensure_ascii=False)}

    report = make_independent_reviewer(
        call=call, timeout_s=30)(_request(root))
    assert report["verdict"] == "PROCEED"
    assert len(prompts) == 2
    assert "TOP-SECRET" not in "\n".join(prompts)
    assert "路径越过审查根目录" in prompts[1]


def test_independent_reviewer_fail_closed_on_bad_report(tmp_path):
    root = tmp_path / "root"
    _repo(root)
    bad = dict(REPORT, reviewer={
        "model": "x", "session": "s", "readonly": False})

    def call(system, user, budget):
        return {"text": json.dumps(bad, ensure_ascii=False)}

    with pytest.raises(IndependentReviewerError):
        make_independent_reviewer(call=call, timeout_s=30)(_request(root))


def test_independent_reviewer_fail_closed_on_model_error(tmp_path):
    root = tmp_path / "root"
    _repo(root)

    def call(system, user, budget):
        raise RuntimeError("boom")

    with pytest.raises(IndependentReviewerError, match="boom"):
        make_independent_reviewer(call=call, timeout_s=30)(_request(root))


def test_independent_reviewer_fail_closed_on_worker_tool_limit(tmp_path):
    root = tmp_path / "root"
    _repo(root)

    def call(system, user, budget):
        return {
            "text": '<tool_call>{"name":"list_files",'
                    '"arguments":{"path":"."}}</tool_call>'}

    with pytest.raises(IndependentReviewerError):
        make_independent_reviewer(
            call=call, max_turns=2, timeout_s=30)(_request(root))


def test_worker_env_drops_parent_credentials(monkeypatch):
    import independent_reviewer as module

    monkeypatch.setenv("PAP_API_KEY", "secret")
    monkeypatch.setenv("AGENT_LONGRUN_API_KEY", "secret")
    env = module._worker_env()
    assert "PAP_API_KEY" not in env
    assert "AGENT_LONGRUN_API_KEY" not in env
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
