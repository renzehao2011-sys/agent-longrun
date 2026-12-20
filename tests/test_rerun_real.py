"""T15-F4: one-click real A/B/C rerun script (offline tests)."""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "rerun_real.py"
    spec = importlib.util.spec_from_file_location("rerun_real", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_dry_run_builds_initial_workspaces_and_commands(tmp_path, capsys):
    module = _module()
    base = tmp_path / "rerun"
    code = module.main([
        "--tasks", "a", "c",
        "--base-dir", str(base),
        "--dry-run",
        "--max-steps", "4",
    ])
    assert code == 0
    assert "[dry-run a]" in capsys.readouterr().out
    for kind in ("a", "c"):
        workspace = base / kind / "ws"
        assert (workspace / "task.txt").is_file()
        assert (workspace / "gates.yaml").is_file()
        assert (workspace / "src").is_dir()
        assert (workspace / "tests").is_dir()
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    assert summary["dry_run"] is True
    assert [item["kind"] for item in summary["tasks"]] == ["a", "c"]
    assert all(item["status"] == "dry_run" for item in summary["tasks"])
    command = summary["tasks"][0]["command"]
    assert "--headless --yes --run --steps 4" in command
    assert "--review-mode milestone --reviewer auto" in command
    assert not (base / "a" / "cli.log").exists()


def test_failed_task_sets_summary_and_nonzero_globally(tmp_path, monkeypatch):
    module = _module()
    calls = []

    def fake_reproduce(kind, target):
        target.mkdir(parents=True)
        (target / "task.txt").write_text("test task", encoding="utf-8")
        (target / "gates.yaml").write_text("gates: []\n", encoding="utf-8")

    def fake_run(command, log_path):
        calls.append(command)
        log_path.write_text("simulated model failure\n", encoding="utf-8")
        return 3

    monkeypatch.setattr(module, "_reproduce_workspace", fake_reproduce)
    monkeypatch.setattr(module, "_run_t15", fake_run)
    base = tmp_path / "failed"
    code = module.main(["--tasks", "b", "--base-dir", str(base)])
    assert code == 1
    assert len(calls) == 1
    summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    record = summary["tasks"][0]
    assert record["kind"] == "b"
    assert record["exit_code"] == 3
    assert record["status"] == "failed"
    assert pathlib.Path(record["log"]).is_file()
    assert summary["all_completed"] is False


def test_existing_base_dir_is_refused(tmp_path):
    module = _module()
    base = tmp_path / "already"
    base.mkdir()
    try:
        module.main(["--tasks", "a", "--base-dir", str(base)])
    except SystemExit as exc:
        assert "already exists" in str(exc)
    else:
        raise AssertionError("existing base dir must be refused")
