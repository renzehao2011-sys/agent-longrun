"""O1 plan.md state model: front-matter, tasks, revision, events, approval.

The plan is the source of truth. ``plan.md`` stores the structured state in
YAML front matter and renders a human-readable task table below it; loading
reads the front matter. ``PlanStore.save`` increments revision atomically and
appends an event. Changing goal/done_when/constraints requires explicit
approval.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import tempfile
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Mapping

import yaml

PLAN_STATE_VERSION = "plan-v1"
TASK_STATUSES = ("pending", "active", "done", "blocked", "parked")
KEY_NODE_STATUSES = ("pending", "active", "done", "blocked")
PROTECTED_FIELDS = ("goal", "done_when", "constraints", "key_nodes")


class PlanValidationError(ValueError):
    """Plan state violates O1 invariants."""


class ApprovalRequired(PermissionError):
    """Attempted to change goal/done_when/constraints without approval."""


@dataclass(frozen=True)
class Task:
    id: str
    title: str = ""
    status: str = "pending"
    parent: str = ""
    hard_deps: tuple[str, ...] = ()
    soft_deps: tuple[str, ...] = ()
    verify: str = ""
    evidence: tuple[str, ...] = ()
    requirement_refs: tuple[str, ...] = ()
    done_when: str = ""
    key_node_id: str = ""
    assumes: tuple[str, ...] = ()


@dataclass(frozen=True)
class KeyNode:
    id: str
    title: str = ""
    done_when: tuple[str, ...] = ()
    status: str = "pending"


@dataclass(frozen=True)
class Plan:
    plan_id: str
    goal: str
    done_when: tuple[str, ...]
    constraints: tuple[str, ...] = ()
    budget: Mapping[str, int | float] = field(default_factory=dict)
    big_step: str = ""
    now: str = ""
    next: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    parked: tuple[str, ...] = ()
    tasks: tuple[Task, ...] = ()
    revision: int = 0
    key_nodes: tuple[KeyNode, ...] = ()
    current_key_node: str = ""


@dataclass(frozen=True)
class Event:
    revision: int
    at: str
    kind: str
    actor: str
    data: Mapping[str, Any] = field(default_factory=dict)


def _tuple(value: Any) -> tuple:
    if value is None:
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(value)
    raise PlanValidationError(f"应为列表/元组，实际是 {type(value).__name__}")


def validate_plan(plan: Plan) -> Plan:
    if not plan.plan_id.strip() or not plan.goal.strip():
        raise PlanValidationError("plan_id 和 goal 不能为空")
    if not plan.done_when or any(not str(item).strip() for item in plan.done_when):
        raise PlanValidationError("done_when 必须非空且不含空项")
    if len(set(plan.done_when)) != len(plan.done_when):
        raise PlanValidationError("done_when 不能重复")
    if not isinstance(plan.budget, Mapping):
        raise PlanValidationError("budget 必须是映射")
    if len(plan.next) > 2:
        raise PlanValidationError("next 最多 2 个")

    key_nodes: dict[str, KeyNode] = {}
    if plan.key_nodes:
        covered: set[str] = set()
        all_done = True
        for node in plan.key_nodes:
            if not node.id.strip() or node.id in key_nodes:
                raise PlanValidationError(
                    f"关键节点 id 空或重复：{node.id!r}")
            if not node.title.strip():
                raise PlanValidationError(f"关键节点 {node.id}: title 不能为空")
            if node.status not in KEY_NODE_STATUSES:
                raise PlanValidationError(
                    f"关键节点 {node.id}: 未知状态 {node.status!r}")
            if not node.done_when:
                raise PlanValidationError(
                    f"关键节点 {node.id}: 至少需要一条 done_when 判据")
            if len(set(node.done_when)) != len(node.done_when):
                raise PlanValidationError(
                    f"关键节点 {node.id}: done_when 不能重复")
            for item in node.done_when:
                if not str(item).strip() or item not in plan.done_when:
                    raise PlanValidationError(
                        f"关键节点 {node.id}: done_when 不在 plan.done_when 中")
                covered.add(item)
            all_done = all_done and node.status == "done"
            key_nodes[node.id] = node
        missing = [item for item in plan.done_when if item not in covered]
        if missing:
            raise PlanValidationError(
                "关键节点没有覆盖全部 plan.done_when：" + ", ".join(missing))
        if plan.current_key_node:
            if plan.current_key_node not in key_nodes:
                raise PlanValidationError(
                    f"current_key_node 引用了不存在的关键节点 "
                    f"{plan.current_key_node}")
            if plan.big_step and not plan.big_step.startswith(
                    f"{plan.current_key_node}:"):
                raise PlanValidationError(
                    "含 key_nodes 时 big_step 必须属于当前关键节点："
                    f"{plan.current_key_node}")
        elif not all_done:
            raise PlanValidationError(
                "存在未完成关键节点时必须指定 current_key_node")
    elif plan.current_key_node:
        raise PlanValidationError("没有 key_nodes 时 current_key_node 必须为空")

    tasks: dict[str, Task] = {}
    for task in plan.tasks:
        if not task.id.strip() or task.id in tasks:
            raise PlanValidationError(f"任务 id 空或重复：{task.id!r}")
        if task.status not in TASK_STATUSES:
            raise PlanValidationError(f"{task.id}: 未知状态 {task.status!r}")
        if task.parent and task.parent == task.id:
            raise PlanValidationError(f"{task.id}: 不能把自己当 parent")
        if task.done_when and task.done_when not in plan.done_when:
            raise PlanValidationError(
                f"{task.id}: done_when 不在 plan.done_when 中")
        if plan.key_nodes:
            if not task.key_node_id or task.key_node_id not in key_nodes:
                raise PlanValidationError(
                    f"{task.id}: key_node_id 缺失或不存在 "
                    f"{task.key_node_id!r}")
            node = key_nodes[task.key_node_id]
            if task.done_when not in node.done_when:
                raise PlanValidationError(
                    f"{task.id}: done_when 不属于关键节点 "
                    f"{task.key_node_id}")
        elif task.key_node_id:
            raise PlanValidationError(
                f"{task.id}: 没有 key_nodes 时 key_node_id 必须为空")
        if task.status == "done" and not task.evidence:
            raise PlanValidationError(f"{task.id}: done 必须有 evidence")
        if len(set(task.assumes)) != len(task.assumes):
            raise PlanValidationError(f"{task.id}: assumes 不能重复")
        for ref in task.assumes:
            if not isinstance(ref, str) or not re.fullmatch(r"D\d+", ref):
                raise PlanValidationError(
                    f"{task.id}: assumes 必须是 D<n> 决策 id：{ref!r}")
        tasks[task.id] = task

    for task in plan.tasks:
        if task.parent and task.parent not in tasks:
            raise PlanValidationError(f"{task.id}: parent 不存在 {task.parent}")
        for dep in (*task.hard_deps, *task.soft_deps):
            if dep == task.id:
                raise PlanValidationError(f"{task.id}: 依赖自己")
            if dep not in tasks:
                raise PlanValidationError(f"{task.id}: 依赖不存在 {dep}")

    for name, ids in (("next", plan.next), ("blocked", plan.blocked),
                      ("parked", plan.parked)):
        if len(set(ids)) != len(ids):
            raise PlanValidationError(f"{name} 不能重复")
        for task_id in ids:
            if task_id not in tasks:
                raise PlanValidationError(f"{name} 引用了不存在的任务 {task_id}")
    if plan.now:
        current = tasks.get(plan.now)
        if current is None:
            raise PlanValidationError(f"now 引用了不存在的任务 {plan.now}")
        if not current.done_when or current.done_when not in plan.done_when:
            raise PlanValidationError(
                f"now={plan.now} 必须映射到 done_when（Task.done_when）")
    return plan


def _task_dict(task: Task) -> dict[str, Any]:
    return asdict(task)


def _plan_dict(plan: Plan) -> dict[str, Any]:
    data = asdict(plan)
    data["budget"] = dict(plan.budget)
    data["key_nodes"] = [asdict(node) for node in plan.key_nodes]
    data["tasks"] = [_task_dict(task) for task in plan.tasks]
    return data


def _cell(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(v) for v in value)
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_plan(plan: Plan) -> str:
    validate_plan(plan)
    front = _plan_dict(plan)
    front["state_version"] = PLAN_STATE_VERSION
    yaml_text = yaml.safe_dump(
        front, allow_unicode=True, sort_keys=False, default_flow_style=False)
    rows = [
        "| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title | key_node | assumes |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for task in plan.tasks:
        rows.append("| " + " | ".join(_cell(value) for value in (
            task.id, task.status, task.parent, task.hard_deps, task.soft_deps,
            task.verify, task.evidence, task.requirement_refs,
            task.done_when, task.title, task.key_node_id, task.assumes,
        )) + " |")
    body = "\n".join(rows)
    if plan.key_nodes:
        key_rows = [
            "| id | status | done_when | title |",
            "|---|---|---|---|",
        ]
        for node in plan.key_nodes:
            key_rows.append("| " + " | ".join(_cell(value) for value in (
                node.id, node.status, node.done_when, node.title,
            )) + " |")
        body += (
            "\n\n## Key Nodes\n\n"
            f"> current_key_node: {plan.current_key_node or '（空）'}\n\n"
            + "\n".join(key_rows)
        )
    return (
        "---\n" + yaml_text + "---\n"
        "## Tasks\n\n"
        "> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。\n\n"
        + body + "\n"
    )


def parse_plan(text: str) -> Plan:
    if not text.startswith("---\n"):
        raise PlanValidationError("plan.md 缺 YAML front matter")
    end = text.find("\n---", 4)
    if end < 0:
        raise PlanValidationError("plan.md front matter 未闭合")
    front = yaml.safe_load(text[4:end])
    if not isinstance(front, dict):
        raise PlanValidationError("front matter 必须是对象")
    if front.pop("state_version", PLAN_STATE_VERSION) != PLAN_STATE_VERSION:
        raise PlanValidationError("plan state_version 不支持")

    try:
        tasks = tuple(
            Task(
                id=item["id"],
                title=item.get("title", ""),
                status=item.get("status", "pending"),
                parent=item.get("parent", ""),
                hard_deps=_tuple(item.get("hard_deps")),
                soft_deps=_tuple(item.get("soft_deps")),
                verify=item.get("verify", ""),
                evidence=_tuple(item.get("evidence")),
                requirement_refs=_tuple(item.get("requirement_refs")),
                done_when=item.get("done_when", ""),
                key_node_id=str(item.get("key_node_id", "") or ""),
                assumes=_tuple(item.get("assumes")),
            )
            for item in (front.get("tasks") or ())
        )
        key_nodes = tuple(
            KeyNode(
                id=str(item["id"]),
                title=str(item.get("title", "")),
                done_when=_tuple(item.get("done_when")),
                status=str(item.get("status", "pending")),
            )
            for item in (front.get("key_nodes") or ())
        )
        plan = Plan(
            plan_id=front["plan_id"],
            goal=front["goal"],
            done_when=_tuple(front.get("done_when")),
            constraints=_tuple(front.get("constraints")),
            budget=dict(front.get("budget") or {}),
            big_step=front.get("big_step", ""),
            now=front.get("now", ""),
            next=_tuple(front.get("next")),
            blocked=_tuple(front.get("blocked")),
            parked=_tuple(front.get("parked")),
            tasks=tasks,
            revision=int(front.get("revision", 0)),
            key_nodes=key_nodes,
            current_key_node=str(front.get("current_key_node", "") or ""),
        )
    except KeyError as exc:
        raise PlanValidationError(f"front matter 缺字段 {exc.args[0]}") from exc
    return validate_plan(plan)


def project_window(plan: Plan, *, max_next: int = 2) -> dict[str, Any]:
    """Return the rolling-window projection: NOW/next/blocked/parked + deps."""
    validate_plan(plan)
    task_map = {task.id: task for task in plan.tasks}
    selected: list[str] = []
    seen: set[str] = set()
    queue = [plan.now, *plan.next[:max_next], *plan.blocked, *plan.parked]
    while queue:
        task_id = queue.pop(0)
        if not task_id or task_id in seen:
            continue
        task = task_map.get(task_id)
        if task is None:
            continue
        seen.add(task_id)
        selected.append(task_id)
        queue.extend((*task.hard_deps, *task.soft_deps))
    data = _plan_dict(plan)
    data["tasks"] = [_task_dict(task_map[task_id]) for task_id in selected]
    data["window_task_ids"] = list(selected)
    data["next"] = list(plan.next[:max_next])
    data.pop("revision", None)
    return data


class PlanStore:
    def __init__(self, root: str | pathlib.Path, *,
                 plan_file: str = "plan.md",
                 events_file: str = "plan.events.jsonl") -> None:
        self.root = pathlib.Path(root)
        self.plan_path = self.root / plan_file
        self.events_path = self.root / events_file
        self.history_dir = self.root / "plan.history"

    def exists(self) -> bool:
        return self.plan_path.is_file()

    def load(self) -> Plan:
        return parse_plan(self.plan_path.read_text(encoding="utf-8"))

    def events(self) -> list[Event]:
        if not self.events_path.is_file():
            return []
        out = []
        for line in self.events_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                out.append(Event(**item))
        return out

    def _append_event(self, kind: str, *, actor: str,
                      data: Mapping[str, Any], revision: int) -> Event:
        event = Event(
            revision=revision,
            at=datetime.now(timezone.utc).isoformat(),
            kind=kind, actor=actor, data=dict(data),
        )
        self.root.mkdir(parents=True, exist_ok=True)
        with self.events_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return event

    def _atomic_write(self, text: str) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp_name = self.plan_path.name + ".tmp"
        fd, tmp = tempfile.mkstemp(
            prefix=tmp_name + ".", dir=str(self.root), text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.plan_path)
        except Exception:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass
            raise

    def save(self, plan: Plan, *, actor: str = "planner", note: str = "",
             approval: str | None = None) -> Plan:
        """Validate, atomically write, bump revision, and append event."""
        validate_plan(plan)
        old = self.load() if self.exists() else None
        if old is not None:
            changed_protected = [
                name for name in PROTECTED_FIELDS
                if getattr(old, name) != getattr(plan, name)
            ]
            if changed_protected and not approval:
                raise ApprovalRequired(
                    "需要审批：修改 " + ", ".join(changed_protected))
        revision = 1 if old is None else old.revision + 1
        new_plan = replace(plan, revision=revision)
        old_text = (self.plan_path.read_text(encoding="utf-8")
                    if old is not None else None)
        if old is not None and old_text is not None:
            self.history_dir.mkdir(parents=True, exist_ok=True)
            snapshot = self.history_dir / f"plan-r{old.revision:04d}.md"
            if not snapshot.exists():
                snapshot.write_text(old_text, encoding="utf-8")
        self._atomic_write(render_plan(new_plan))
        old_data = _plan_dict(old) if old is not None else None
        new_data = _plan_dict(new_plan)
        changed = [
            key for key in new_data
            if old_data is None or old_data.get(key) != new_data.get(key)
        ]
        self._append_event(
            "plan.created" if old is None else "plan.updated",
            actor=actor, revision=revision,
            data={"changed": changed, "note": note, "approval": approval},
        )
        return new_plan

    def snapshot_path(self, revision: int) -> pathlib.Path:
        return self.history_dir / f"plan-r{int(revision):04d}.md"

    def append_event(self, kind: str, *, actor: str,
                     data: Mapping[str, Any] | None = None) -> Event:
        revision = self.load().revision if self.exists() else 0
        return self._append_event(
            kind, actor=actor, data=data or {}, revision=revision)
