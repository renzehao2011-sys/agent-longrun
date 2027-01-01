"""V11-RUN-TOOL offline tests: rebuild workspace, dry-run, explicit real."""
from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "run_real_project.py"
    spec = importlib.util.spec_from_file_location("run_real_project", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _git_repo(tmp_path: pathlib.Path) -> pathlib.Path:
    repo = tmp_path / "source"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "a.py").write_text("value = 1\n", encoding="utf-8")
    (repo / "tests" / "test_a.py").write_text(
        "from src.a import value\n\ndef test_value():\n    assert value == 1\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "tests@example.com"],
        check=True)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.name", "tests"], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "-m", "initial"], check=True)
    return repo


def _task_files(tmp_path: pathlib.Path):
    task = tmp_path / "task.txt"
    gates = tmp_path / "gates.yaml"
    task.write_text("修复 src/a.py 并验证 tests/test_a.py", encoding="utf-8")
    gates.write_text("gates: []\n", encoding="utf-8")
    return task, gates


def test_dry_run_rebuilds_workspace_and_prints_explicit_command(
        tmp_path, monkeypatch, capsys):
    module = _module()
    repo = _git_repo(tmp_path)
    task, gates = _task_files(tmp_path)
    overlay = tmp_path / "overlay"
    (overlay / "tests").mkdir(parents=True)
    (overlay / "tests" / "test_overlay.py").write_text(
        "def test_overlay():\n    assert True\n", encoding="utf-8")
    extra = tmp_path / "extra.py"
    extra.write_text("X = 1\n", encoding="utf-8")
    workspace = tmp_path / "fresh" / "ws"

    def fail_run(*args, **kwargs):
        raise AssertionError("dry-run must not call the real CLI")

    monkeypatch.setattr(module, "_run_cli", fail_run)
    code = module.main([
        "--workspace", str(workspace),
        "--source-repo", str(repo),
        "--snapshot", "HEAD",
        "--task-file", str(task),
        "--gates", str(gates),
        "--overlay", str(overlay),
        "--copy-file", f"{extra}=tests/test_extra.py",
        "--path", "src/a.py",
        "--max-steps", "4",
    ])
    assert code == 0
    out = capsys.readouterr().out
    assert "dry-run: workspace rebuilt" in out
    assert "--headless --yes --run --steps 4" in out
    assert (workspace / "src" / "a.py").is_file()
    assert (workspace / "tests" / "test_overlay.py").is_file()
    assert (workspace / "tests" / "test_extra.py").read_text(
        encoding="utf-8") == "X = 1\n"
    assert (workspace / "task.txt").read_text(
        encoding="utf-8") == task.read_text(encoding="utf-8")
    summary_path = workspace.parent / f"{workspace.name}.summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["dry_run"] is True
    assert summary["real_enabled"] is False
    assert summary["snapshot"] == "HEAD"
    assert "--review-mode milestone --reviewer auto" in summary["command"]
    assert "--path src/a.py" in summary["command"]
    assert not (workspace.parent / f"{workspace.name}.run.log").exists()


def test_real_mode_requires_explicit_flag_and_summarizes(
        tmp_path, monkeypatch, capsys):
    module = _module()
    repo = _git_repo(tmp_path)
    task, gates = _task_files(tmp_path)
    calls = []

    def fake_run(command, log_path):
        calls.append(command)
        log_path.write_text("simulated model run\n", encoding="utf-8")
        return 0

    monkeypatch.setattr(module, "_run_cli", fake_run)
    workspace = tmp_path / "real" / "ws"
    code = module.main([
        "--workspace", str(workspace),
        "--source-repo", str(repo),
        "--snapshot", "HEAD",
        "--task-file", str(task),
        "--gates", str(gates),
        "--real",
        "--reviewer", "none",
        "--max-steps", "2",
    ])
    assert code == 0
    assert len(calls) == 1
    assert "--no-review" in calls[0]
    summary_path = workspace.parent / f"{workspace.name}.summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["dry_run"] is False
    assert summary["real_enabled"] is True
    assert summary["exit_code"] == 0
    assert pathlib.Path(summary["log"]).is_file()
    assert pathlib.Path(summary["receipt"]).is_file()
    receipt = json.loads(pathlib.Path(summary["receipt"]).read_text(
        encoding="utf-8"))
    assert receipt["receipt_version"] == "run-receipt-v1"
    assert "run_summary" in summary
    assert "simulated model run" in pathlib.Path(summary["log"]).read_text(
        encoding="utf-8")
    assert "summary:" in capsys.readouterr().out


def test_existing_workspace_is_refused(tmp_path):
    module = _module()
    repo = _git_repo(tmp_path)
    task, gates = _task_files(tmp_path)
    workspace = tmp_path / "taken"
    workspace.mkdir()
    with pytest.raises(SystemExit, match="already exists"):
        module.main([
            "--workspace", str(workspace),
            "--source-repo", str(repo),
            "--snapshot", "HEAD",
            "--task-file", str(task),
            "--gates", str(gates),
        ])
