"""Run one real T15 task on a target repository.

This CLI loads the PAP env file, builds the real runtime, asks/confirms the
initial plan, then executes at most ``--steps`` T15 steps. ``--run`` (or
``--max-steps``) uses ``T15Driver.run`` so the short planner can continue the
next sliding window automatically; bare ``--steps`` keeps the old one-by-one
``run_step`` behaviour.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

from gate_adapter import load_manifest
from core.system import DEFAULT_EXECUTOR_SLOT
from t22_fullauto import FullAutoConfig
from t15_driver import DriverError
from t15_runtime import build_t15_runtime, load_env_file


def _ask(question):
    print(f"\n{question.id}: {question.question}")
    for index, option in enumerate(question.options, 1):
        print(f"  {index}. {option}")
    try:
        answer = input("选择（可输入文字）> ").strip()
    except EOFError:
        return None
    if answer.isdigit():
        index = int(answer)
        if 1 <= index <= len(question.options):
            return question.options[index - 1]
    return answer or None


def _confirm(draft, *, yes: bool) -> bool:
    print("\n=== 待确认的长程规划框架 ===")
    print("framework:", draft.framework or draft.plan)
    specs = tuple(getattr(draft, "key_node_specs", ()) or ())
    if specs:
        print("key_nodes:")
        for node in specs:
            print(f"- {node.id} [{node.status}] {node.title} "
                  f"done_when={list(node.done_when)}")
        print("current_key_node:", getattr(draft, "current_key_node", ""))
    else:
        print("key_nodes:", list(draft.key_nodes))
    for task in draft.tasks:
        print(
            f"- {task.id}: {task.title} (verify={task.verify}, "
            f"done_when={task.done_when}, key_node={task.key_node_id})")
    if yes:
        return True
    try:
        return input("确认进入执行？[y/N] > ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def _hitl_approver(outcome, operation) -> bool:
    print(
        f"\nHITL 待审批：request_id={outcome.request_id} "
        f"risk={outcome.risk} kind={operation.kind}")
    print(f"  params={operation.params}")
    print(f"  reason={outcome.reason}")
    try:
        return input("允许该操作？[y/N] > ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15")
    parser.add_argument("task")
    parser.add_argument("--root", required=True)
    parser.add_argument("--test", default=None, help="target test file for runner")
    parser.add_argument("--manifest", required=True, help="gate manifest YAML")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--slot", default=DEFAULT_EXECUTOR_SLOT)
    parser.add_argument("--steps", type=int, default=1)
    parser.add_argument("--run", action="store_true",
                        help="use T15Driver.run with short-planner continuation")
    parser.add_argument("--max-steps", type=int, default=None,
                        help="max steps for --run; implies --run")
    parser.add_argument("--max-total-questions", type=int, default=None,
                        help="cap total initial-planning questions")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--no-review", action="store_true")
    parser.add_argument("--reviewer",
                        choices=("model", "tool", "auto", "independent"),
                        default="auto")
    parser.add_argument(
        "--review-mode",
        choices=("auto", "every_step", "milestone", "key_node"),
        default="auto")
    parser.add_argument("--path", action="append", default=None,
                        help="source path for executor (repeatable)")
    parser.add_argument("--allow-path", action="append", default=None,
                        help="explicit extra writable path pattern (repeatable; denylist still wins)")
    parser.add_argument("--allow-signature-change", action="store_true",
                        help="allow explicit function signature changes in this run")
    parser.add_argument("--hitl-shadow", action="store_true",
                        help="record HITL operation shadow requests (never blocks)")
    parser.add_argument(
        "--hitl-mode",
        choices=("off", "shadow", "ask", "auto", "full"),
        default=None,
        help="pre-execution HITL mode (default: legacy off/shadow flag)")
    parser.add_argument("--hitl-resume", action="store_true",
                        help="attach the active HITL run instead of rotating")
    parser.add_argument("--hitl-risk-reviewer-model", default=None)
    parser.add_argument("--hitl-interactive", action="store_true",
                        help="prompt y/N when a HITL operation is pending")
    parser.add_argument(
        "--decision-reviewer", choices=("off", "model"), default="off",
        help="O6 decision reviewer: off (default) or independent model")
    parser.add_argument("--decision-reviewer-model", default=None)
    parser.add_argument("--decision-batch-size", type=int, default=3)
    parser.add_argument("--decision-step-limit", type=int, default=None)
    parser.add_argument("--decision-artifact-limit", type=int, default=None)
    parser.add_argument(
        "--replan-reviewer", choices=("off", "model"), default="off",
        help="optional independent model review of short replans")
    parser.add_argument("--replan-reviewer-model", default=None)
    parser.add_argument("--max-replans", type=int, default=None)
    parser.add_argument("--max-replan-streak", type=int, default=None)
    parser.add_argument("--full-auto", action="store_true",
                        help="opt-in T22 minimal controlled full-auto recovery "
                             "(requires --run or --max-steps)")
    parser.add_argument("--full-auto-max-cycles", type=int, default=3)
    parser.add_argument("--full-auto-max-review-rounds", type=int, default=2)
    parser.add_argument("--full-auto-max-stall", type=int, default=2)
    parser.add_argument("--full-auto-max-reviewer-tokens", type=int,
                        default=20000)
    parser.add_argument("--full-auto-reviewer-model", default=None)
    parser.add_argument("--env-file", default="/root/.config/pap/.env")
    parser.add_argument("--run-id", default=None,
                        help="explicit cost/run id; starts a new independent run")
    args = parser.parse_args(argv)
    if args.max_steps is not None and args.max_steps < 1:
        parser.error("--max-steps 必须 >= 1")
    if (args.max_total_questions is not None
            and args.max_total_questions < 1):
        parser.error("--max-total-questions 必须 >= 1")
    if args.hitl_resume and args.hitl_mode not in ("ask", "auto", "full"):
        parser.error("--hitl-resume 需要 --hitl-mode ask/auto/full")
    if args.hitl_interactive and (
            args.hitl_mode not in ("ask", "auto", "full")):
        parser.error("--hitl-interactive 需要 --hitl-mode ask/auto/full")
    if args.hitl_interactive and args.headless:
        parser.error("--hitl-interactive 不能与 --headless 同用")
    if args.full_auto and not (
            args.run or args.max_steps is not None):
        parser.error(
            "--full-auto 需要与 --run 或 --max-steps 一起使用"
            "（恢复循环运行在 driver.run 内）")
    for name in ("full_auto_max_cycles", "full_auto_max_review_rounds",
                 "full_auto_max_stall", "full_auto_max_reviewer_tokens"):
        if getattr(args, name) < 1:
            parser.error(f"--{name.replace('_', '-')} 必须 >= 1")
    if args.decision_batch_size < 1:
        parser.error("--decision-batch-size 必须 >= 1")
    for name in ("decision_step_limit", "decision_artifact_limit",
                 "max_replans", "max_replan_streak"):
        value = getattr(args, name)
        if value is not None and value < 1:
            parser.error(f"--{name.replace('_', '-')} 必须 >= 1")

    load_env_file(args.env_file)
    root = pathlib.Path(args.root).resolve()
    manifest = load_manifest(args.manifest)
    auto_config = None
    if args.full_auto:
        auto_config = FullAutoConfig(
            enabled=True,
            max_cycles=args.full_auto_max_cycles,
            max_review_rounds=args.full_auto_max_review_rounds,
            max_stall=args.full_auto_max_stall,
            max_reviewer_tokens=args.full_auto_max_reviewer_tokens,
        )
    runtime = build_t15_runtime(
        root, test_path=args.test, manifest=manifest,
        model=args.model, slot=args.slot, headless=args.headless,
        use_reviewer=not args.no_review,
        reviewer_kind=args.reviewer,
        paths=tuple(args.path) if args.path else None,
        allow_paths=tuple(args.allow_path) if args.allow_path else None,
        allow_signature_change=args.allow_signature_change,
        review_mode=args.review_mode,
        run_id=args.run_id,
        hitl_shadow=args.hitl_shadow,
        hitl_mode=args.hitl_mode,
        hitl_resume=args.hitl_resume,
        hitl_risk_reviewer_model=args.hitl_risk_reviewer_model,
        hitl_approver=_hitl_approver if args.hitl_interactive else None,
        full_auto=args.full_auto,
        full_auto_config=auto_config,
        auto_reviewer_model=args.full_auto_reviewer_model,
        decision_reviewer_model=(
            (args.decision_reviewer_model or args.model)
            if args.decision_reviewer == "model" else None),
        decision_batch_size=args.decision_batch_size,
        decision_step_limit=args.decision_step_limit,
        decision_artifact_limit=args.decision_artifact_limit,
        replan_reviewer_model=(
            (args.replan_reviewer_model or args.model)
            if args.replan_reviewer == "model" else None),
        max_replans=args.max_replans,
        max_replan_streak=args.max_replan_streak,
    )
    prepare_kwargs = {}
    if args.headless:
        prepare_kwargs["allow_assume"] = True
    else:
        prepare_kwargs["answerer"] = _ask
    if args.max_total_questions is not None:
        prepare_kwargs["max_total_questions"] = args.max_total_questions
    try:
        prepared = runtime.prepare(
            args.task,
            confirm=lambda draft: _confirm(draft, yes=args.yes),
            **prepare_kwargs,
        )
    except (DriverError, ValueError) as exc:
        print(f"prepare failed: {exc}")
        return 2
    print(f"\nprepare: {prepared.status} {prepared.reason}")
    if prepared.status != "ready":
        return 2
    print(f"plan revision: {prepared.plan.revision}")
    if args.test:
        conflicts = []
        for task in prepared.plan.tasks:
            verifies = " ".join((task.verify, task.done_when, task.title))
            tests = [item for item in re.findall(r"[\w./-]+\.py", verifies)
                     if "test" in item.lower()]
            if tests and args.test not in tests:
                conflicts.append(task.id)
        if conflicts:
            print(
                f"prepare failed: --test {args.test} 与任务 verify 冲突 "
                f"{conflicts}；多任务请去掉 --test，按 task.verify 推导")
            return 2
    if args.run or args.max_steps is not None:
        max_steps = args.max_steps if args.max_steps is not None else args.steps
        result = runtime.run(max_steps=max(1, max_steps))
        for record in result.steps:
            print(
                f"step {record.task_id}: {record.status} "
                f"{record.reason}"
            )
        reason = getattr(result, "reason", "")
        print(f"run: {result.status}" + (f" — {reason}" if reason else ""))
        if result.status != "completed":
            if result.status == "revise_required":
                print("目标偏离阻断：请用 t15_human.py drift-revise "
                      "--reason 'REVISE: ...' 记录说明后继续。")
            elif result.status == "human_reproject_required":
                print("目标偏离达人工门槛：请人工重新立项/审批 done_when。")
            if args.full_auto:
                print("全自动已停止：查看 "
                      f"{root / 't22_auto' / 'journal.jsonl'} 与 "
                      f"{root / 't22_auto' / 'reviews'}/。")
            return 3
        print("plan tasks complete")
        print(f"plan: {root / 'plan.md'}")
        print(f"log:  {root / 'run.log.md'}")
        return 0
    for _ in range(max(1, args.steps)):
        record = runtime.run_step()
        if record.status == "idle":
            plan = runtime.driver.store.load()
            driver = getattr(runtime, "driver", None)
            complete = all(task.status == "done" for task in plan.tasks)
            if driver is not None and hasattr(driver, "is_plan_complete"):
                complete = driver.is_plan_complete(plan)
            if complete:
                print("plan tasks complete")
                print(f"plan: {root / 'plan.md'}")
                print(f"log:  {root / 'run.log.md'}")
                return 0
            print("当前任务已完成，但仍有未完成关键节点；"
                  "请用 --run/--max-steps 继续中规划。")
        print(
            f"step {record.task_id}: {record.status} "
            f"{record.reason}"
        )
        if record.status == "revise_required":
            print("目标偏离阻断：请用 t15_human.py drift-revise "
                  "--reason 'REVISE: ...' 记录说明后继续。")
        elif record.status == "human_reproject_required":
            print("目标偏离达人工门槛：请人工重新立项/审批 done_when。")
        if record.status != "ok":
            return 3
    print(f"plan: {root / 'plan.md'}")
    print(f"log:  {root / 'run.log.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
