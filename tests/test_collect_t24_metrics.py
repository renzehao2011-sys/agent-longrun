"""T24: offline metric collection from rerun outputs."""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "collect_t24_metrics.py"
    spec = importlib.util.spec_from_file_location("collect_t24_metrics", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _write_workspace(root: pathlib.Path, *, warn: int = 0) -> None:
    root.mkdir(parents=True)
    events = [
        {"kind": "drift.warn"} for _ in range(warn)
    ] + [
        {"kind": "drift.revise_required"},
        {"kind": "drift.human_required"},
        {"kind": "decision.progress_reviewed"},
        {"kind": "decision.assumed"},
        {"kind": "plan.updated"},
    ]
    (root / "plan.events.jsonl").write_text(
        "\n".join(json.dumps(item) for item in events) + "\n",
        encoding="utf-8",
    )
    (root / "drift.state.json").write_text(json.dumps({
        "status": "active",
        "unmapped_streak": 2,
        "done_when_changes_after_revise": 1,
        "revise_history": [{"plan_revision": 1}],
    }), encoding="utf-8")
    (root / "run.log.md").write_text(
        "成本预警\n成本预警\nCost warning\n", encoding="utf-8")
    (root / "cost.jsonl").write_text(
        "\n".join(json.dumps(item) for item in (
            {"tokens_in": 10, "tokens_out": 20, "elapsed_ms": 5},
            {"tokens_in": 30, "tokens_out": 40, "elapsed_ms": 7},
        )) + "\n",
        encoding="utf-8",
    )


def test_collects_metrics_from_rerun_base(tmp_path):
    module = _module()
    base = tmp_path / "run-base"
    base.mkdir()
    for kind, warn, run_text, exit_code, status in (
        ("a", 2, "run: needs_clarification — gaps", 3, "failed"),
        ("b", 0, "run: completed", 0, "completed"),
    ):
        workspace = base / kind / "ws"
        _write_workspace(workspace, warn=warn)
        log = base / kind / "cli.log"
        log.write_text(run_text + "\n", encoding="utf-8")
    summary = {
        "model": "deepseek-flash",
        "reviewer": "auto",
        "review_mode": "milestone",
        "tasks": [
            {"kind": "a", "workspace": str(base / "a" / "ws"),
             "log": str(base / "a" / "cli.log"),
             "exit_code": 3, "status": "failed"},
            {"kind": "b", "workspace": str(base / "b" / "ws"),
             "log": str(base / "b" / "cli.log"),
             "exit_code": 0, "status": "completed"},
        ],
    }
    (base / "summary.json").write_text(
        json.dumps(summary), encoding="utf-8")
    out = tmp_path / "metrics.json"
    assert module.main([str(base), "--out", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["aggregate"]["runs"] == 2
    assert payload["aggregate"]["completed"] == 1
    assert payload["aggregate"]["failed"] == 1
    assert payload["aggregate"]["needs_clarification"] == 1
    assert payload["aggregate"]["drift_warn"] == 2
    assert payload["aggregate"]["drift_revise_required"] == 2
    assert payload["aggregate"]["drift_human_required"] == 2
    assert payload["aggregate"]["budget_warnings"] == 4
    assert payload["aggregate"]["decision_progress_reviewed"] == 2
    assert payload["aggregate"]["tokens_in"] == 80
    assert payload["aggregate"]["tokens_out"] == 120
    assert payload["runs"][0]["run_result"].startswith("run: needs_clarification")


def test_accepts_raw_task_workspace(tmp_path, capsys):
    module = _module()
    workspace = tmp_path / "raw-ws"
    _write_workspace(workspace, warn=1)
    assert module.main([str(workspace)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["aggregate"]["runs"] == 1
    assert payload["aggregate"]["drift_warn"] == 1
    assert payload["aggregate"]["needs_clarification"] == 0
