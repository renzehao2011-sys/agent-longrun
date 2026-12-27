"""Model-backed T15 planners for initial and short-range planning.

The planner only returns structured PlanDraft/ShortPlan candidates. It does
not execute, edit files, or silently approve a plan. Callers inject a model
call; tests use stub calls.
"""
from __future__ import annotations

import json
import pathlib
import re
from dataclasses import replace
from typing import Any, Callable, Mapping, Sequence

from core.llm import call as llm_call
from plan_state import Task
from planning_loop import PlanDraft
from t15_driver import ShortPlan, ShortPlanRequest

PLANNER_MAX_ATTEMPTS = 4

PLANNER_SYSTEM = (
    "你是 agent-pap 长程 T15 的 planner。\n"
    "只输出一个合法 JSON 对象，不要 Markdown、代码块、解释或尾随文字；"
    "不要尾随逗号；字符串里的双引号必须转义。\n"
    "你不执行、不改文件，只规划当前大步骤；不要编造仓库里没有的事实。\n"
    "每个任务必须可执行并有可验证的 done_when/verify；"
    "task.done_when 必须保留原任务里的精确验收字段、标签、字段名和接口约定，"
    "不能只写概括；"
    "任务 title 必须写出目标文件路径和函数/符号，便于 executor 定位；"
    "verify 必须引用仓库实际存在的测试文件路径（如 tests/test_x.py），"
    "不要写不存在的测试文件。"
    "缺信息就写进 gaps，让上层继续问 T9 questioner。\n"
    "T15 executor 是代码/文件修改执行器；每步之后 O3 gate 会运行验收。"
    "不要单独规划只读取、只运行测试或纯验证任务；"
    "把这类要求合并到修改任务的 verify/done_when。\n"
    "实际任务数按需要决定，不设固定数量。"
)

INITIAL_SCHEMA = """{
  "plan_id": "P1",
  "goal": "总目标",
  "done_when": ["可执行判据"],
  "constraints": [],
  "budget": {"rounds": 3},
  "big_step": "当前大步骤",
  "now": "T1",
  "next": ["T2"],
  "blocked": [],
  "parked": [],
  "tasks": [{
    "id": "T1", "title": "任务说明", "status": "pending",
    "parent": "", "hard_deps": [], "soft_deps": [],
    "verify": "要跑的验收", "evidence": [],
    "requirement_refs": [], "done_when": "D1"
  }],
  "framework": "规划框架",
  "key_nodes": ["关键节点"],
  "gaps": ["如果缺信息列缺口；没有则 []"],
  "plan": "给用户确认的计划说明"
}"""

SHORT_SCHEMA = """{
  "tasks": [{
    "id": "T3", "title": "下一大步骤任务", "status": "pending",
    "parent": "", "hard_deps": [], "soft_deps": [],
    "verify": "要跑的验收", "evidence": [],
    "requirement_refs": [], "done_when": "D1"
  }],
  "big_step": "新大步骤",
  "now": "T3",
  "next": [],
  "blocked": [],
  "parked": [],
  "gaps": []
}"""


class PlannerOutputError(ValueError):
    """Model planner output does not match the protocol."""


_ANCHOR_RE = re.compile(r"^A\d+$")


def _requirement_refs(raw: Any) -> tuple[str, ...]:
    out: list[str] = []
    for item in raw or ():
        value = str(item).strip().lstrip("#")
        if _ANCHOR_RE.match(value) and value not in out:
            out.append(value)
    return tuple(out)


def _default_call(model: str) -> Callable[..., dict]:
    return lambda system, user, budget: llm_call(
        model, str(system).encode("utf-8"), user, budget)


def _call(call: Callable[..., dict] | None, model: str) -> Callable[..., dict]:
    return call or _default_call(model)


def _json_object(text: str) -> dict:
    if not isinstance(text, str):
        raise PlannerOutputError("planner response must be text")
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise PlannerOutputError("no JSON object found in planner response")
    try:
        parsed = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise PlannerOutputError(f"invalid planner JSON: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise PlannerOutputError("planner response must be an object")
    return parsed


def _task(raw: Mapping[str, Any]) -> Task:
    if not isinstance(raw, Mapping):
        raise PlannerOutputError("task must be an object")
    try:
        return Task(
            id=str(raw["id"]),
            title=str(raw.get("title", "")),
            status=str(raw.get("status", "pending")),
            parent=str(raw.get("parent", "")),
            hard_deps=tuple(raw.get("hard_deps") or ()),
            soft_deps=tuple(raw.get("soft_deps") or ()),
            verify=str(raw.get("verify", "")),
            evidence=tuple(raw.get("evidence") or ()),
            requirement_refs=_requirement_refs(raw.get("requirement_refs")),
            done_when=str(raw.get("done_when", "")),
        )
    except KeyError as exc:
        raise PlannerOutputError(f"task missing {exc.args[0]}") from exc


def _tasks(raw: Any) -> tuple[Task, ...]:
    if not isinstance(raw, list):
        raise PlannerOutputError("tasks must be a list")
    return tuple(_task(item) for item in raw)


def _normalize_done_when(task: Task, done_when: tuple[str, ...]) -> Task:
    if not task.done_when or task.done_when in done_when:
        return task
    match = re.match(r"^D(\d+)(?:\s*[：:].*)?$", task.done_when)
    if match:
        index = int(match.group(1)) - 1
        if 0 <= index < len(done_when):
            return replace(task, done_when=done_when[index])
    return task


def _files(root: pathlib.Path, limit: int = 40) -> list[str]:
    out = []
    for base in ("src", "tests"):
        folder = root / base
        if folder.is_dir():
            out.extend(str(path.relative_to(root)) for path in sorted(folder.rglob("*"))
                       if path.is_file())
    return out[:limit]


def _file_context(root: pathlib.Path, limit: int = 6,
                  per_file: int = 2000, total: int = 8000) -> str:
    blocks = []
    used = 0
    for item in _files(root):
        path = root / item
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        remaining = total - used
        if remaining <= 0:
            break
        block = f"## {item}\n{text[:min(per_file, remaining)]}\n"
        blocks.append(block)
        used += len(block)
        if len(blocks) >= limit:
            break
    return "\n".join(blocks) or "（无源文件内容）"


def build_initial_prompt(task: str, root: str | pathlib.Path, *,
                         plan: str, gaps: Sequence[str],
                         round_no: int, requirements_text: str) -> str:
    root = pathlib.Path(root)
    files = "\n".join(f"- {item}" for item in _files(root)) or "（无）"
    context = _file_context(root)
    return (
        f"# 用户任务\n{task}\n\n"
        f"# 仓库文件\n{files}\n\n"
        f"# 源文件内容（只读节选）\n{context}\n\n"
        f"# 已有 REQUIREMENTS\n{requirements_text or '（无）'}\n\n"
        f"# 当前计划\n{plan or '（无）'}\n\n"
        f"# 待补缺口\n{list(gaps)}\n\n"
        f"# 规划轮次\n{round_no}\n\n"
        f"# 输出契约\n{INITIAL_SCHEMA}\n"
        "只规划当前大步骤，任务要能交给 T15 executor；"
        "executor 只做代码/文件修改，测试由每步 O3 gate 自动跑；"
        "不要单独生成只读/测试/纯验证任务。"
        "done_when 只放可由任务代码变更或测试结果验证的判据；"
        "“不要修改测试”这类约束放 constraints，不要另列成 done_when。"
        "budget.rounds 必须 ≥ 本计划待执行任务数（每个任务至少一步），"
        "不能少写；需要更多轮可以更大。"
        "next 最多 2 个任务 id（滚动窗口的后续候选），不要列出全部剩余任务。"
        "requirement_refs 只能填 REQUIREMENTS 里确实存在且已答的 A<n> 锚点，"
        "没有就写 []；不要填任务描述、编号或问题文本。"
        "文件内容已经提供；不要因为“执行时需要再读取确认”而写 gaps——"
        "这种情况用读取任务覆盖即可。gaps 只放会影响验收目标/范围/用户决策、"
        "且仓库文件无法回答的信息。"
    )


def build_short_prompt(request: ShortPlanRequest) -> str:
    window = json.dumps(dict(request.window), ensure_ascii=False, indent=2)
    tasks = "\n".join(
        f"- {task.id} [{task.status}] done_when={task.done_when!r} "
        f"evidence={list(task.evidence)}"
        for task in request.plan.tasks
    ) or "（无）"
    requirements = request.requirements_text or "（无）"
    return (
        f"# 为什么重规划\n{request.reason}\n\n"
        f"# 当前滚动窗口\n{window}\n\n"
        f"# 全部任务状态与证据（已完成任务不要重复）\n{tasks}\n\n"
        f"# 已有 REQUIREMENTS\n{requirements}\n\n"
        f"# 输出契约\n{SHORT_SCHEMA}\n"
        "只给下一大步骤的新任务，旧 done 任务不要重复；"
        "executor 只做代码/文件修改，测试由每步 O3 gate 自动跑；"
        "不要单独生成只读/测试/纯验证任务。"
        "测试文件未修改等约束已由 executor 可写范围/门禁保证，"
        "不要为这类纯验证项生成任务或 gaps；没有代码任务就返回 tasks=[]。"
        "如果已有 REQUIREMENTS 的回答约束了任务范围/验收，必须遵守，"
        "并在 task.requirement_refs 里只引用确实存在且已答的 A<n> 锚点；"
        "没有就写 []，不要填任务描述或编号。"
        "next 最多 2 个任务 id，只放滚动窗口的后续候选。"
        "新任务的 done_when 必须逐字复制窗口 done_when 中的一条，"
        "或写 D1/D2 这类序号（序号由 planner 适配器映射）；"
        "不要改写、补充词语后当作新判据。"
        "如果已完成任务的证据已经覆盖当前目标、没有下一大步骤，"
        "必须返回 tasks=[]；缺信息写 gaps。"
    )


def parse_initial_plan(text: str) -> PlanDraft:
    raw = _json_object(text)
    try:
        done_when = tuple(str(item) for item in (raw.get("done_when") or ()))
        tasks = tuple(
            _normalize_done_when(task, done_when)
            for task in _tasks(raw.get("tasks") or []))
        budget = _initial_budget(raw.get("budget"), tasks)
        next_ids = _next_ids(raw.get("next"))
        return PlanDraft(
            plan=str(raw.get("plan", "")),
            gaps=tuple(str(item) for item in (raw.get("gaps") or ())),
            framework=str(raw.get("framework", "")),
            key_nodes=tuple(str(item) for item in (raw.get("key_nodes") or ())),
            done_when=done_when,
            budget=budget,
            plan_id=str(raw.get("plan_id", "")),
            goal=str(raw.get("goal", "")),
            constraints=tuple(str(item) for item in (raw.get("constraints") or ())),
            big_step=str(raw.get("big_step", "")),
            now=str(raw.get("now", "")),
            next=next_ids,
            blocked=tuple(str(item) for item in (raw.get("blocked") or ())),
            parked=tuple(str(item) for item in (raw.get("parked") or ())),
            tasks=tasks,
        )
    except (TypeError, ValueError) as exc:
        raise PlannerOutputError(str(exc)) from exc


def _initial_budget(raw: Any, tasks: Sequence[Task]) -> dict[str, Any]:
    """Initial-plan budget must cover the pending tasks at least one step each."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise PlannerOutputError("budget must be an object")
    budget = dict(raw)
    rounds_value = budget.get("rounds")
    if rounds_value is None:
        return budget
    if isinstance(rounds_value, bool):
        raise PlannerOutputError("budget.rounds must be a positive integer")
    try:
        rounds = int(rounds_value)
    except (TypeError, ValueError) as exc:
        raise PlannerOutputError(
            "budget.rounds must be a positive integer") from exc
    if rounds < 0:
        raise PlannerOutputError(
            "budget.rounds must be a positive integer")
    pending = sum(1 for task in tasks if task.status != "done")
    if pending and rounds < pending:
        raise PlannerOutputError(
            f"budget.rounds={rounds} 小于待执行任务数 {pending}；"
            f"请把 budget.rounds 设为至少 {pending}，"
            "否则任务会被预算提前截断")
    budget["rounds"] = rounds
    return budget


def parse_short_plan(text: str,
                     done_when: tuple[str, ...] = ()) -> ShortPlan:
    raw = _json_object(text)
    try:
        tasks = tuple(
            _normalize_done_when(task, done_when)
            for task in _tasks(raw.get("tasks") or []))
        return ShortPlan(
            tasks=tasks,
            big_step=str(raw.get("big_step", "")),
            now=str(raw.get("now", "")),
            next=_next_ids(raw.get("next")),
            blocked=tuple(str(item) for item in (raw.get("blocked") or ())),
            parked=tuple(str(item) for item in (raw.get("parked") or ())),
            gaps=tuple(str(item) for item in (raw.get("gaps") or ())),
        )
    except (TypeError, ValueError) as exc:
        raise PlannerOutputError(str(exc)) from exc


def _next_ids(raw: Any) -> tuple[str, ...]:
    """Rolling-window next list is capped at two ids by plan_state."""
    values = tuple(str(item) for item in (raw or ()))
    if len(values) > 2:
        raise PlannerOutputError(
            f"next 最多 2 个，实际 {len(values)} 个；"
            "只保留滚动窗口里接下来最多 2 个任务 id，不要列出全部剩余任务")
    return values

def make_initial_planner(call: Callable[..., dict] | None = None,
                         model: str = "deepseek-flash",
                         max_tokens: int = 1800):
    fn = _call(call, model)

    def planner(task, root, *, plan, gaps, round_no, clarification):
        requirements = getattr(clarification, "requirements_text", "") or ""
        user = build_initial_prompt(
            task, root, plan=plan, gaps=tuple(gaps or ()),
            round_no=round_no, requirements_text=requirements,
        )
        last_error = ""
        for attempt in range(PLANNER_MAX_ATTEMPTS):
            attempt_user = user
            if last_error:
                attempt_user += (
                    "\n\n# 上次输出问题\n"
                    f"{last_error}\n"
                    "请重新输出完整 JSON，遵守输出契约与字段约束。\n"
                )
            out = fn(PLANNER_SYSTEM, attempt_user, max_tokens)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            try:
                return parse_initial_plan(text)
            except PlannerOutputError as exc:
                last_error = str(exc)
                if attempt == PLANNER_MAX_ATTEMPTS - 1:
                    raise

    return planner


def make_short_planner(call: Callable[..., dict] | None = None,
                       model: str = "deepseek-flash",
                       max_tokens: int = 1200):
    fn = _call(call, model)

    def short_planner(request: ShortPlanRequest) -> ShortPlan:
        window_done = tuple(
            str(item) for item in (request.window.get("done_when") or ()))
        for attempt in range(PLANNER_MAX_ATTEMPTS):
            out = fn(PLANNER_SYSTEM, build_short_prompt(request), max_tokens)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            try:
                return parse_short_plan(text, window_done)
            except PlannerOutputError:
                if attempt == PLANNER_MAX_ATTEMPTS - 1:
                    raise

    return short_planner
