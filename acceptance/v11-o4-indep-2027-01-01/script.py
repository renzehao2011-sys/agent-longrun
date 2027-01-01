"""Controlled independent-process O4 reviewer evidence (no real model calls)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from checkpoint_review import ReviewRequest
from gate_adapter import GateManifest, GateResult, LayerResult
from independent_reviewer import (
    IndependentReviewerError,
    make_independent_reviewer,
)
from t15_runtime import build_t15_runtime

EVIDENCE = pathlib.Path(__file__).resolve().parent
BASE = pathlib.Path("/tmp/v11-o4-indep-2027-01-01")
if BASE.exists():
    shutil.rmtree(BASE)
BASE.mkdir(parents=True)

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
    "summary": "controlled independent review",
}


def _repo(root: pathlib.Path) -> None:
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(
        "def f():\n    return 2\n", encoding="utf-8")


def _request(root: pathlib.Path) -> ReviewRequest:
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
        gate=gate, changed_paths=("src/a.py",), review_id="R1",
    )


def _hashes(root: pathlib.Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix():
            hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*") if path.is_file()
    }


def _report_call(counters: dict):
    def call(system, user, budget):
        counters["calls"] += 1
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "tokens_in": 30, "tokens_out": 12,
        }

    return call


# ── Scenario A: child process + harness-attested identity + read-only root ──
root_direct = BASE / "direct-root"
_repo(root_direct)
before_direct = _hashes(root_direct)
counters_direct = {"calls": 0}
report_direct = make_independent_reviewer(
    call=_report_call(counters_direct), model="stub-independent",
    timeout_s=30)(_request(root_direct))
direct = {
    "verdict": report_direct["verdict"],
    "reviewer": report_direct["reviewer"],
    "model_calls": counters_direct["calls"],
    "workspace_unchanged": _hashes(root_direct) == before_direct,
    "reviews_archive_created_by_adapter": (root_direct / "reviews").exists(),
}

# ── Scenario B: worker tool loop runs pytest in an isolated copy ──
root_tool = BASE / "tool-root"
_repo(root_tool)
(root_tool / "tests").mkdir()
(root_tool / "tests" / "test_a.py").write_text(
    "from pathlib import Path\n"
    "from src.a import f\n\n"
    "def test_f():\n"
    "    assert f() == 2\n"
    "    Path('marker.txt').write_text('worker-copy')\n",
    encoding="utf-8",
)
before_tool = _hashes(root_tool)
counters_tool = {"calls": 0}


def call_tool(system, user, budget):
    counters_tool["calls"] += 1
    if counters_tool["calls"] == 1:
        return {
            "text": '<tool_call>{"name":"run_check","arguments":'
                    '{"test":"tests/test_a.py"}}</tool_call>',
            "tokens_in": 20, "tokens_out": 8,
        }
    return {
        "text": json.dumps(REPORT, ensure_ascii=False),
        "tokens_in": 21, "tokens_out": 9,
    }


report_tool = make_independent_reviewer(
    call=call_tool, timeout_s=60)(_request(root_tool))
tool = {
    "verdict": report_tool["verdict"],
    "model_calls": counters_tool["calls"],
    "workspace_unchanged": _hashes(root_tool) == before_tool,
    "marker_in_original": (root_tool / "marker.txt").exists(),
    "pytest_cache_in_original": (root_tool / ".pytest_cache").exists(),
    "reviews_archive_created_by_adapter": (root_tool / "reviews").exists(),
}

# ── Scenario C: tool path escape is rejected and secret is not exposed ──
root_escape = BASE / "escape-root"
_repo(root_escape)
(BASE / "secret.txt").write_text("TOP-SECRET", encoding="utf-8")
prompts = []


def call_escape(system, user, budget):
    prompts.append(user)
    if len(prompts) == 1:
        return {
            "text": '<tool_call>{"name":"read_file","arguments":'
                    '{"path":"../secret.txt"}}</tool_call>',
        }
    return {"text": json.dumps(REPORT, ensure_ascii=False)}


report_escape = make_independent_reviewer(
    call=call_escape, timeout_s=30)(_request(root_escape))
escape = {
    "verdict": report_escape["verdict"],
    "model_calls": len(prompts),
    "secret_in_prompts": "TOP-SECRET" in "\n".join(prompts),
    "path_escape_error_in_prompts": "路径越过审查根目录" in prompts[1],
}

# ── Scenario D: invalid report fails closed across the process boundary ──
root_fail = BASE / "fail-root"
_repo(root_fail)
before_fail = _hashes(root_fail)
bad = dict(REPORT, reviewer={
    "model": "x", "session": "s", "readonly": False})


def call_bad(system, user, budget):
    return {"text": json.dumps(bad, ensure_ascii=False)}


fail_error = ""
try:
    make_independent_reviewer(
        call=call_bad, timeout_s=30)(_request(root_fail))
except IndependentReviewerError as exc:
    fail_error = f"{type(exc).__name__}: {exc}"
fail_closed = {
    "raised": bool(fail_error),
    "error": fail_error,
    "workspace_unchanged": _hashes(root_fail) == before_fail,
}

# ── Scenario E: runtime wiring and reviewer cost accounting ──
root_runtime = BASE / "runtime-root"
_repo(root_runtime)
counters_runtime = {"calls": 0}


def call_runtime(system, user, budget):
    counters_runtime["calls"] += 1
    return {
        "text": json.dumps(REPORT, ensure_ascii=False),
        "tokens_in": 40, "tokens_out": 16,
    }


runtime = build_t15_runtime(
    root_runtime, manifest=GateManifest(gates=()), call=call_runtime,
    reviewer_kind="independent",
)
report_runtime = runtime.driver.reviewer(_request(root_runtime))
cost = runtime.cost_ledger.summary()
reviewer_cost = cost["by_component"].get("reviewer", {})
runtime_result = {
    "verdict": report_runtime["verdict"],
    "model_calls": counters_runtime["calls"],
    "reviewer_component_calls": reviewer_cost.get("calls", 0),
    "reviewer_tokens_in": reviewer_cost.get("tokens_in", 0),
    "reviewer_tokens_out": reviewer_cost.get("tokens_out", 0),
    "reviewer_errors": reviewer_cost.get("errors", 0),
}

result = {
    "mode": "controlled independent-process reviewer; no real model calls",
    "direct_process": direct,
    "worker_tool_loop": tool,
    "path_escape": escape,
    "fail_closed": fail_closed,
    "runtime_cost": runtime_result,
}
(EVIDENCE / "result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps(result, ensure_ascii=False, indent=2))
