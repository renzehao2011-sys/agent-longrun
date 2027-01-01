#!/usr/bin/env python3
"""Rebuild a real project snapshot and optionally run T15 with real models.

One command for the rerun flows currently spread across ``acceptance/``:

1. ``git archive`` a real repo snapshot into a fresh workspace;
2. overlay frozen tests/evidence files and copy task/gates files;
3. print the exact ``t15_cli.py`` command (dry-run, the default);
4. only with ``--real`` call the model and then write a one-page summary.

Evidence like task/gates/overlays is supplied by the caller; this tool never
edits accepted fixtures and never runs a real model by default.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
T15_CLI = REPO / "t15_cli.py"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from run_summary import render_text, summarize
from run_receipt import ensure_receipt, receipt_path
from core.system import DEFAULT_EXECUTOR_SLOT


def _git_archive(source_repo: pathlib.Path, snapshot: str,
                 workspace: pathlib.Path) -> None:
    archive = subprocess.run(
        ["git", "-C", str(source_repo), "archive", snapshot],
        check=True, stdout=subprocess.PIPE,
    )
    subprocess.run(
        ["tar", "-x", "-C", str(workspace)],
        input=archive.stdout, check=True,
    )


def _copy_overlay(overlay: pathlib.Path, workspace: pathlib.Path) -> None:
    if not overlay.is_dir():
        raise SystemExit(f"overlay is not a directory: {overlay}")
    shutil.copytree(overlay, workspace, dirs_exist_ok=True)


def _copy_file(spec: str, workspace: pathlib.Path) -> None:
    source_text, sep, dest_text = spec.partition("=")
    if not sep or not source_text or not dest_text:
        raise SystemExit(f"--copy-file must be SRC=DEST, got: {spec!r}")
    dest = pathlib.PurePosixPath(dest_text)
    if dest.is_absolute() or ".." in dest.parts:
        raise SystemExit(f"--copy-file DEST must stay inside workspace: {spec!r}")
    source = pathlib.Path(source_text).expanduser()
    if not source.is_file():
        raise SystemExit(f"--copy-file source is not a file: {source}")
    target = workspace.joinpath(*dest.parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _build_command(task: str, workspace: pathlib.Path,
                   args: argparse.Namespace) -> list[str]:
    command = [
        sys.executable, str(T15_CLI), task,
        "--root", str(workspace),
        "--manifest", str(workspace / "gates.yaml"),
        "--model", args.model,
        "--slot", args.slot,
        "--headless", "--yes", "--run", "--steps", str(args.max_steps),
        "--review-mode", args.review_mode,
    ]
    if args.test:
        command.extend(["--test", args.test])
    if args.reviewer == "none":
        command.append("--no-review")
    else:
        command.extend(["--reviewer", args.reviewer])
    for path in args.path or ():
        command.extend(["--path", path])
    for path in args.allow_path or ():
        command.extend(["--allow-path", path])
    if args.env_file:
        command.extend(["--env-file", args.env_file])
    if args.run_id:
        command.extend(["--run-id", args.run_id])
    return command


def _run_cli(command: list[str], log_path: pathlib.Path) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, cwd=str(REPO), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="")
            log.write(line)
            log.flush()
        return process.wait()


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(REPO), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=10,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="run-real-project",
        description=(
            "Rebuild a repo snapshot + overlays into a workspace; dry-run "
            "by default, real model run only with --real."
        ),
    )
    parser.add_argument("--workspace", required=True,
                        help="fresh workspace path (must not exist)")
    parser.add_argument("--source-repo", required=True)
    parser.add_argument("--snapshot", required=True,
                        help="git commit/tag/ref for git archive")
    parser.add_argument("--task-file", required=True,
                        help="task.txt; copied into workspace")
    parser.add_argument("--gates", required=True,
                        help="gates.yaml; copied into workspace")
    parser.add_argument("--overlay", action="append", default=[],
                        help="directory copied over workspace root (repeatable)")
    parser.add_argument("--copy-file", action="append", default=[],
                        help="SRC=DEST extra file copy (repeatable)")
    parser.add_argument("--path", action="append", default=[],
                        help="writable source path for t15_cli (repeatable)")
    parser.add_argument("--allow-path", action="append", default=[],
                        help="extra writable allow path (repeatable)")
    parser.add_argument("--test", default=None)
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--slot", default=DEFAULT_EXECUTOR_SLOT)
    parser.add_argument(
        "--reviewer", choices=("model", "tool", "auto", "independent", "none"),
        default="auto")
    parser.add_argument(
        "--review-mode", choices=("every_step", "milestone"),
        default="milestone")
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--env-file", default="/root/.config/pap/.env")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--real", action="store_true",
                        help="explicitly allow real-model execution")
    parser.add_argument("--summary", default=None,
                        help="summary JSON path (default: next to workspace)")
    parser.add_argument("--log", default=None,
                        help="CLI log path for --real (default: next to workspace)")
    args = parser.parse_args(argv)
    if args.max_steps < 1:
        parser.error("--max-steps must be >= 1")

    workspace = pathlib.Path(args.workspace).expanduser().resolve()
    if workspace.exists():
        raise SystemExit(
            f"workspace already exists: {workspace} (choose a fresh path)")
    source_repo = pathlib.Path(args.source_repo).expanduser().resolve()
    if not source_repo.is_dir():
        raise SystemExit(f"source repo is not a directory: {source_repo}")
    task_path = pathlib.Path(args.task_file).expanduser().resolve()
    gates_path = pathlib.Path(args.gates).expanduser().resolve()
    if not task_path.is_file():
        raise SystemExit(f"task file is not a file: {task_path}")
    if not gates_path.is_file():
        raise SystemExit(f"gates file is not a file: {gates_path}")
    task = task_path.read_text(encoding="utf-8").strip()
    if not task:
        raise SystemExit(f"task file is empty: {task_path}")

    workspace.parent.mkdir(parents=True, exist_ok=True)
    workspace.mkdir()
    _git_archive(source_repo, args.snapshot, workspace)
    shutil.copy2(task_path, workspace / "task.txt")
    shutil.copy2(gates_path, workspace / "gates.yaml")
    for overlay in args.overlay:
        _copy_overlay(pathlib.Path(overlay).expanduser().resolve(), workspace)
    for spec in args.copy_file:
        _copy_file(spec, workspace)

    command = _build_command(task, workspace, args)
    summary_path = (
        pathlib.Path(args.summary).expanduser().resolve()
        if args.summary else workspace.parent / f"{workspace.name}.summary.json"
    )
    log_path = (
        pathlib.Path(args.log).expanduser().resolve()
        if args.log else workspace.parent / f"{workspace.name}.run.log"
    )
    payload = {
        "tool": "run_real_project",
        "dry_run": not args.real,
        "real_enabled": bool(args.real),
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "workspace": str(workspace),
        "source_repo": str(source_repo),
        "snapshot": args.snapshot,
        "repo_commit": _git_head(),
        "task_file": str(task_path),
        "gates": str(gates_path),
        "overlays": [str(pathlib.Path(item).expanduser().resolve())
                     for item in args.overlay],
        "copy_files": list(args.copy_file),
        "command": shlex.join(command),
        "model": args.model,
        "slot": args.slot,
        "reviewer": args.reviewer,
        "review_mode": args.review_mode,
        "max_steps": args.max_steps,
    }
    if not args.real:
        payload["run_summary"] = summarize(workspace)
        payload["finished_at"] = datetime.now().astimezone().isoformat(
            timespec="seconds")
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        print(f"dry-run: workspace rebuilt at {workspace}")
        print(f"dry-run command: {payload['command']}")
        print(f"summary: {summary_path}")
        return 0

    print(f"workspace: {workspace}")
    print(f"command: {payload['command']}")
    exit_code = _run_cli(command, log_path)
    ensure_receipt(workspace)
    payload["exit_code"] = exit_code
    payload["log"] = str(log_path)
    payload["receipt"] = str(receipt_path(workspace))
    payload["finished_at"] = datetime.now().astimezone().isoformat(
        timespec="seconds")
    summary = summarize(workspace)
    payload["run_summary"] = summary
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"summary: {summary_path}")
    print(render_text(summary))
    return 0 if exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
