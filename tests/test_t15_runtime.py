"""End-to-end T15 wiring with real questioner/clarify/planner/runner/reviewer adapters."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

import pytest

from checkpoint_review import ReviewRequest
from core.protocol import build_response
from gate_adapter import GateManifest, LayerResult
from t15_runtime import build_t15_runtime, load_env_file
from workflow import questioner as questioner_mod


PLAN = {
    "plan_id": "P1", "goal": "修 f", "done_when": ["D1"],
    "constraints": [], "budget": {"rounds": 2}, "big_step": "S1",
    "now": "T1", "next": [], "blocked": [], "parked": [],
    "tasks": [{
        "id": "T1", "title": "改 src/a.py 的 f 返回 2",
        "status": "pending", "done_when": "D1",
        "verify": "tests/test_a.py",
    }],
    "framework": "F1", "key_nodes": ["M1"], "gaps": [],
    "plan": "先改 f 再验收",
}

REPORT = {
    "protocol": "checkpoint-review-v1", "review_id": "R1",
    "reviewer": {"model": "stub", "session": "independent", "readonly": True},
    "node": {"id": "T1", "kind": "key_node", "plan_revision": 1},
    "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
    "artifacts": [{"path": "src/a.py", "content_hash": "sha256:x"}],
    "findings": [], "preserve": [], "assumption_check": [],
    "not_reviewed": [], "unverified": [],
    "human_required": False, "verdict": "PROCEED",
    "summary": "ok",
}


def _repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text(
        "def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_a.py").write_text(
        "from src.a import f\n\ndef test_f():\n    assert f() == 2\n",
        encoding="utf-8")


@pytest.mark.parametrize("reviewer_kind", ("model", "tool", "independent"))
def test_runtime_runs_prepare_step_with_stub_models(tmp_path, reviewer_kind):
    _repo(tmp_path)
    envelope_text = build_response(
        status="ok", actions=["- mut: src/a.py#/f"], note="fix f",
        code="def f():\n    return 2\n",
    )

    def call(system, user, budget):
        if "需求澄清 questioner" in system:
            return {"text": '{"ambiguity":[]}'}
        if "长程 T15 的 planner" in system:
            return {"text": json.dumps(PLAN, ensure_ascii=False)}
        if "独立只读审查者" in system:
            return {"text": json.dumps(REPORT, ensure_ascii=False)}
        return {"text": envelope_text}

    runtime = build_t15_runtime(
        tmp_path, test_path="tests/test_a.py",
        manifest=GateManifest(gates=()), call=call,
        reviewer_kind=reviewer_kind,
    )
    prepared = runtime.prepare("改 src/a.py 的 f 返回 2", confirm=lambda d: True)
    assert prepared.status == "ready"
    record = runtime.run_step()
    assert record.status == "ok"
    assert runtime.driver.store.load().tasks[0].status == "done"
    assert (tmp_path / "src" / "a.py").read_text(
        encoding="utf-8").endswith("return 2\n")
    assert (tmp_path / "run.log.md").is_file()
    assert list((tmp_path / "reviews").glob("*.json"))
    summary = runtime.cost_ledger.summary()
    assert {"questioner", "planner", "executor", "reviewer"} <= set(
        summary["by_component"])
    stages = list(summary["by_stage"].values())
    assert any(stage["phase"] == "planning" for stage in stages)
    assert any(stage["phase"] == "step" and stage["task_id"] == "T1"
               for stage in stages)


def test_runtime_planner_reviewer_default_to_json_object(monkeypatch, tmp_path):
    _repo(tmp_path)
    seen = []

    def fake_call(model, system, user, budget, **kwargs):
        seen.append(kwargs.get("response_format"))
        if "T15 的 planner" in system:
            return {"text": json.dumps(PLAN, ensure_ascii=False)}
        if "独立只读审查者" in system:
            return {"text": json.dumps(REPORT, ensure_ascii=False)}
        return {"text": '{"ambiguity":[]}'}

    monkeypatch.setattr("t15_runtime.core_llm.call", fake_call)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()), reviewer_kind="model",
    )
    runtime.initial_planner(
        "改 src/a.py 的 f 返回 2", tmp_path, plan="", gaps=(), round_no=1,
        clarification=SimpleNamespace(requirements_text=""),
    )
    assert seen[-1] == {"type": "json_object"}
    request = ReviewRequest(
        root=tmp_path, node_id="T1", node_kind="key_node",
        plan_revision=1, layer="milestone", trigger="test",
        gate=LayerResult(layer="milestone", requires_review=False, results=()),
        changed_paths=("src/a.py",),
    )
    runtime.driver.reviewer(request)
    assert seen[-1] == {"type": "json_object"}


def test_load_env_file_does_not_override_existing(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text(
        "PAP_TEST_ENV_A=from-file\n"
        "PAP_TEST_ENV_B='quoted'\n"
        "export PAP_TEST_ENV_C=exported\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("PAP_TEST_ENV_A", raising=False)
    monkeypatch.setenv("PAP_TEST_ENV_B", "existing")
    monkeypatch.delenv("PAP_TEST_ENV_C", raising=False)
    assert load_env_file(path) == path
    assert os.environ["PAP_TEST_ENV_A"] == "from-file"
    assert os.environ["PAP_TEST_ENV_B"] == "existing"
    assert os.environ["PAP_TEST_ENV_C"] == "exported"


def test_runtime_uses_explicit_run_id_without_cost_run_marker(tmp_path):
    _repo(tmp_path)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": ""},
        run_id="run-explicit",
    )
    assert runtime.cost_ledger.run_id == "run-explicit"
    assert not (tmp_path / "cost.run").exists()


def test_runtime_wires_decision_reviewer_and_thresholds(tmp_path):
    _repo(tmp_path)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": "{}"},
        decision_reviewer_model="stub-decision",
        decision_batch_size=2,
        decision_step_limit=3,
        decision_artifact_limit=4,
    )
    driver = runtime.driver
    assert driver.decision_reviewer is not None
    assert driver.decision_queue.batch_size == 2
    assert driver.decision_step_limit == 3
    assert driver.decision_artifact_limit == 4


def test_runtime_wires_replan_reviewer_and_limits(tmp_path):
    _repo(tmp_path)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": "{}"},
        replan_reviewer=lambda request: True,
        max_replans=2,
        max_replan_streak=3,
    )
    driver = runtime.driver
    assert driver.replan_reviewer is not None
    assert driver.max_replans == 2
    assert driver.max_replan_streak == 3


def test_runtime_builds_model_replan_reviewer(tmp_path):
    _repo(tmp_path)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": "{}"},
        replan_reviewer_model="stub-replan",
    )
    assert runtime.driver.replan_reviewer is not None


def test_runtime_records_explicit_allow_paths(tmp_path):
    _repo(tmp_path)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": ""},
        allow_paths=("experiments/*.py",),
    )
    events = runtime.driver.store.events()
    assert any(
        event.kind == "executor.allow_paths"
        and event.data.get("allow_paths") == ["experiments/*.py"]
        for event in events
    )
    assert "显式扩展本次可写路径" in (
        tmp_path / "run.log.md").read_text(encoding="utf-8")


def test_runtime_retries_questioner_format_error_once(tmp_path, monkeypatch):
    _repo(tmp_path)
    calls = []

    def flaky(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise questioner_mod.QuestionerOutputError("bad json once")
        return []

    monkeypatch.setattr(questioner_mod, "propose_ambiguity", flaky)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": ""},
    )
    assert runtime.questioner("task", tmp_path) == []
    assert len(calls) == 2


def test_runtime_questioner_format_error_raises_after_retry(tmp_path, monkeypatch):
    _repo(tmp_path)
    calls = []

    def always_bad(*args, **kwargs):
        calls.append(1)
        raise questioner_mod.QuestionerOutputError("still bad")

    monkeypatch.setattr(questioner_mod, "propose_ambiguity", always_bad)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": ""},
    )
    try:
        runtime.questioner("task", tmp_path)
    except ValueError as exc:
        assert "still bad" in str(exc)
    else:
        raise AssertionError("must not silently treat bad questioner output")
    assert len(calls) == 4
