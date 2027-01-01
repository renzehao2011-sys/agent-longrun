#!/usr/bin/env python3
"""One-click real-model rerun of the accepted T15 A/B/C long tasks.

By default this creates a fresh temporary base directory, rebuilds the initial
broken A/B/C workspaces with reproduce_initial.py, and runs t15_cli.py for each
task using the current default real-model settings. It never modifies the
accepted fixtures under acceptance/runs/.

This script invokes a real model and consumes API quota. Use --dry-run to only
rebuild the initial workspaces and print the commands.

Usage:
    python3 tools/rerun_real.py
    python3 tools/rerun_real.py --tasks a c
    python3 tools/rerun_real.py --base-dir /tmp/t15-rerun --max-steps 12
    python3 tools/rerun_real.py --dry-run --base-dir /tmp/t15-dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
T15_CLI = REPO / "t15_cli.py"
REPRODUCE = REPO / "acceptance" / "runs" / "reproduce_initial.py"


def _reproduce_workspace(kind: str, target: pathlib.Path) -> None:
    subprocess.run(
        [sys.executable, str(REPRODUCE), kind, str(target)],
        cwd=str(REPO), check=True,
    )


def _build_command(kind: str, root: pathlib.Path, args: argparse.Namespace) -> list[str]:
    task = (root / "task.txt").read_text(encoding="utf-8").strip()
    if not task:
        raise SystemExit(f"{kind}: task.txt is empty")
    command = [
        sys.executable, str(T15_CLI), task,
        "--root", str(root),
        "--manifest", str(root / "gates.yaml"),
        "--model", args.model,
        "--slot", args.slot,
        "--headless", "--yes",
        "--run", "--steps", str(args.max_steps),
        "--review-mode", args.review_mode,
        "--reviewer", args.reviewer,
    ]
    if args.env_file:
        command.extend(["--env-file", args.env_file])
    return command


def _run_t15(command: list[str], log_path: pathlib.Path) -> int:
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
        prog="rerun-real-t15",
        description="Rebuild A/B/C initial workspaces and rerun real T15 tasks.",
    )
    parser.add_argument(
        "--tasks", nargs="+", choices=("a", "b", "c"),
        default=("a", "b", "c"), help="tasks to rerun (default: a b c)",
    )
    parser.add_argument(
        "--base-dir", default=None,
        help="fresh output directory; default: a new temporary directory",
    )
    parser.add_argument("--max-steps", type=int, default=12)
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--slot", default="v_lean")
    parser.add_argument(
        "--reviewer", choices=("model", "tool", "auto", "independent"),
        default="auto")
    parser.add_argument(
        "--review-mode", choices=("every_step", "milestone"),
        default="milestone",
    )
    parser.add_argument(
        "--env-file", default="/root/.config/pap/.env",
        help="PAP env file passed to t15_cli",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="rebuild initial workspaces and print commands without calling a model",
    )
    args = parser.parse_args(argv)
    if args.max_steps < 1:
        parser.error("--max-steps must be >= 1")
    if len(set(args.tasks)) != len(args.tasks):
        parser.error("--tasks must not contain duplicates")

    if args.base_dir:
        base = pathlib.Path(args.base_dir).resolve()
        if base.exists():
            raise SystemExit(
                f"base directory already exists: {base} (choose a fresh path)")
        base.mkdir(parents=True)
    else:
        base = pathlib.Path(tempfile.mkdtemp(prefix="t15-rerun-"))

    started = datetime.now().astimezone().isoformat(timespec="seconds")
    summary = {
        "started_at": started,
        "base_dir": str(base),
        "dry_run": bool(args.dry_run),
        "repo_commit": _git_head(),
        "model": args.model,
        "slot": args.slot,
        "reviewer": args.reviewer,
        "review_mode": args.review_mode,
        "max_steps": args.max_steps,
        "tasks": [],
    }
    summary_path = base / "summary.json"
    print(f"base: {base}")
    print(f"tasks: {', '.join(args.tasks)}")

    for kind in args.tasks:
        task_dir = base / kind
        task_dir.mkdir()
        workspace = task_dir / "ws"
        _reproduce_workspace(kind, workspace)
        command = _build_command(kind, workspace, args)
        log_path = task_dir / "cli.log"
        record = {
            "kind": kind,
            "workspace": str(workspace),
            "command": shlex.join(command),
            "log": str(log_path) if not args.dry_run else "",
        }
        if args.dry_run:
            record.update(exit_code=None, status="dry_run")
            print(f"[dry-run {kind}] {record['command']}")
        else:
            print(f"\n=== rerun {kind} ({started}) ===")
            exit_code = _run_t15(command, log_path)
            record.update(
                exit_code=exit_code,
                status="completed" if exit_code == 0 else "failed",
            )
            print(f"=== {kind}: exit_code={exit_code}, log={log_path} ===")
        summary["tasks"].append(record)
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    summary["finished_at"] = datetime.now().astimezone().isoformat(
        timespec="seconds")
    summary["all_completed"] = (
        all(item["exit_code"] == 0 for item in summary["tasks"])
        if not args.dry_run else None
    )
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"summary: {summary_path}")
    if args.dry_run:
        return 0
    return 0 if summary["all_completed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
