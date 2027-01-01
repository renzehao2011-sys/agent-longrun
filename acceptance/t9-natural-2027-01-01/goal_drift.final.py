"""T19 structured goal-drift monitor.

Deterministic checks only: map the current NOW task's ``done_when`` to an
approved plan criterion, track consecutive unmapped observations, and surface
WARN / REVISE / human-reproject levels. No model call is made here.
"""
from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from dag_scheduler import readiness
from plan_state import Plan, PlanStore, Task, parse_plan

DRIFT_FILE = "drift.state.json"
LEVEL_OK = "ok"
LEVEL_WARN = "warn"
LEVEL_REVISE = "revise_required"
LEVEL_HUMAN = "human_reproject_required"


class GoalDriftError(ValueError):
    """Goal-drift state or operation is invalid."""


@dataclass(frozen=True)
class DriftPolicy:
    unmapped_limit: int = 3
    done_when_change_limit: int = 2
    warn_on_unmapped: bool = True
    warn_on_target_change: bool = True


@dataclass
class DriftState:
    baseline_goal: str = ""
    baseline_done_when: tuple[str, ...] = ()
    approved_done_when: tuple[str, ...] = ()
    approved_done_when_revision: int = 0
    unmapped_streak: int = 0
    status: str = "active"
    revise_history: list[dict[str, Any]] = field(default_factory=list)
    done_when_changes_after_revise: int = 0
    last_warn_key: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_goal": self.baseline_goal,
            "baseline_done_when": list(self.baseline_done_when),
            "approved_done_when": list(self.approved_done_when),
            "approved_done_when_revision": self.approved_done_when_revision,
            "unmapped_streak": self.unmapped_streak,
            "status": self.status,
            "revise_history": list(self.revise_history),
            "done_when_changes_after_revise": self.done_when_changes_after_revise,
            "last_warn_key": self.last_warn_key,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DriftState":
        return cls(
            baseline_goal=str(data.get("baseline_goal") or ""),
            baseline_done_when=tuple(data.get("baseline_done_when") or ()),
            approved_done_when=tuple(data.get("approved_done_when") or ()),
            approved_done_when_revision=int(
                data.get("approved_done_when_revision") or 0),
            unmapped_streak=int(data.get("unmapped_streak") or 0),
            status=str(data.get("status") or "active"),
            revise_history=list(data.get("revise_history") or []),
            done_when_changes_after_revise=int(
                data.get("done_when_changes_after_revise") or 0),
            last_warn_key=str(data.get("last_warn_key") or ""),
        )


@dataclass(frozen=True)
class DriftReport:
    level: str
    reason: str = ""
    mapped: tuple[str, ...] = ()
    unmapped_streak: int = 0
    done_when_changes_after_revise: int = 0
    plan_revision: int = 0


class GoalDriftMonitor:
    def __init__(self, root: str | pathlib.Path, *,
                 store: PlanStore | None = None,
                 policy: DriftPolicy | None = None,
                 filename: str = DRIFT_FILE) -> None:
        self.root = pathlib.Path(root)
        self.store = store or PlanStore(self.root)
        self.policy = policy or DriftPolicy()
        self.path = self.root / filename

    # ── persistence ───────────────────────────────────────

    def load_state(self) -> DriftState | None:
        if not self.path.is_file():
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise GoalDriftError(f"drift state 无法解析：{exc}") from exc
        if not isinstance(data, dict):
            raise GoalDriftError("drift state 必须是 JSON 对象")
        return DriftState.from_dict(data)

    def _save_state(self, state: DriftState) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(state.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def _initial_baseline(self, plan: Plan) -> tuple[str, tuple[str, ...]]:
        snapshot = self.store.snapshot_path(1)
        if plan.revision > 1 and snapshot.is_file():
            try:
                first = parse_plan(snapshot.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                first = None
            if first is not None:
                return first.goal, first.done_when
        return plan.goal, plan.done_when

    def initialize(self, plan: Plan, *, overwrite: bool = False) -> DriftState:
        state = None if overwrite else self.load_state()
        if state is None:
            goal, done_when = self._initial_baseline(plan)
            state = DriftState(
                baseline_goal=goal,
                baseline_done_when=done_when,
                approved_done_when=done_when,
            )
        self._sync_changes(plan, state)
        self._save_state(state)
        return state

    # ── plan/revision sync ────────────────────────────────

    def _events(self) -> list:
        try:
            return self.store.events() if self.store.exists() else []
        except (OSError, ValueError):
            return []

    def _sync_changes(self, plan: Plan, state: DriftState) -> None:
        events = self._events()
        done_when_changes = [
            event for event in events
            if event.kind == "plan.updated"
            and "done_when" in (event.data.get("changed") or ())
        ]
        if done_when_changes:
            latest = max(done_when_changes, key=lambda event: event.revision)
            if (latest.data.get("approval")
                    and latest.revision > state.approved_done_when_revision):
                source = self._plan_at_revision(plan, latest.revision)
                if source is not None:
                    state.approved_done_when = source.done_when
                    state.approved_done_when_revision = latest.revision
        if state.revise_history:
            floor = min(
                int(item.get("plan_revision", 0) or 0)
                for item in state.revise_history
            )
            state.done_when_changes_after_revise = sum(
                1 for event in done_when_changes
                if event.revision > floor and event.data.get("approval")
            )
        else:
            state.done_when_changes_after_revise = 0
        if state.done_when_changes_after_revise >= self.policy.done_when_change_limit:
            state.status = LEVEL_HUMAN

    def _plan_at_revision(self, plan: Plan, revision: int) -> Plan | None:
        if revision == plan.revision:
            return plan
        snapshot = self.store.snapshot_path(revision)
        if not snapshot.is_file():
            return None
        try:
            return parse_plan(snapshot.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    # ── mapping and level evaluation ──────────────────────

    @staticmethod
    def _effective_task(plan: Plan) -> Task | None:
        by_id = {item.id: item for item in plan.tasks}
        if plan.now:
            current = by_id.get(plan.now)
            if current is not None and current.status != "done":
                return current
        else:
            active = next(
                (item for item in plan.tasks if item.status == "active"),
                None,
            )
            if active is not None:
                return active
        ready = readiness(plan).ready
        return by_id.get(ready[0]) if ready else None

    @classmethod
    def _map_now(cls, plan: Plan, state: DriftState) -> tuple[tuple[str, ...], str]:
        task = cls._effective_task(plan)
        if task is None:
            return (), "没有可执行的 NOW 任务"
        if not task.done_when:
            return (), f"任务 {task.id} 没有 done_when"
        if task.done_when not in plan.done_when:
            return (), f"任务 {task.id} 的 done_when 不在 plan.done_when"
        if task.done_when not in state.approved_done_when:
            return (), f"任务 {task.id} 的 done_when 未获批准或不在基线"
        return (task.done_when,), ""

    def observe(self, plan: Plan) -> DriftReport:
        state = self.initialize(plan)
        if state.status == LEVEL_HUMAN:
            self._save_state(state)
            return DriftReport(
                LEVEL_HUMAN,
                reason="REVISE 后 done_when 已改动达到阈值，需要人工重新立项",
                unmapped_streak=state.unmapped_streak,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        if state.status == LEVEL_REVISE:
            self._save_state(state)
            return DriftReport(
                LEVEL_REVISE,
                reason="连续未映射步骤达到阈值，需要写 REVISE: 说明",
                unmapped_streak=state.unmapped_streak,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        if all(task.status == "done" for task in plan.tasks):
            state.unmapped_streak = 0
            invalid = tuple(
                task.id for task in plan.tasks
                if (not task.done_when
                    or task.done_when not in plan.done_when
                    or task.done_when not in state.approved_done_when)
            )
            if invalid:
                state.status = LEVEL_REVISE
                self._save_state(state)
                return DriftReport(
                    LEVEL_REVISE,
                    reason=("终态检查失败：done 任务 done_when 未命中已批准集合："
                            + ", ".join(invalid)),
                    unmapped_streak=state.unmapped_streak,
                    done_when_changes_after_revise=state.done_when_changes_after_revise,
                    plan_revision=plan.revision,
                )
            self._save_state(state)
            return DriftReport(
                LEVEL_OK,
                reason="终态检查通过：所有 done 任务都映射到已批准 done_when",
                mapped=tuple(sorted({
                    task.done_when for task in plan.tasks
                })),
                unmapped_streak=0,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        mapped, unmapped_reason = self._map_now(plan, state)
        target_changed = (
            state.approved_done_when != state.baseline_done_when
        )
        target_key = "target:" + "|".join(state.approved_done_when)
        target_warn = (
            self.policy.warn_on_target_change
            and target_changed
            and state.last_warn_key != target_key
        )
        if mapped:
            state.unmapped_streak = 0
            if target_warn:
                state.last_warn_key = target_key
                self._save_state(state)
                return DriftReport(
                    LEVEL_WARN,
                    reason="已批准的 done_when 偏离初始计划基线，需留意目标变化",
                    mapped=mapped,
                    unmapped_streak=state.unmapped_streak,
                    done_when_changes_after_revise=state.done_when_changes_after_revise,
                    plan_revision=plan.revision,
                )
            self._save_state(state)
            return DriftReport(
                LEVEL_OK,
                reason="NOW 已映射到已批准 done_when",
                mapped=mapped,
                unmapped_streak=state.unmapped_streak,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        state.unmapped_streak += 1
        if state.unmapped_streak >= self.policy.unmapped_limit:
            state.status = LEVEL_REVISE
            self._save_state(state)
            return DriftReport(
                LEVEL_REVISE,
                reason=(f"连续 {state.unmapped_streak} 步未映射：{unmapped_reason}；"
                        "需要写 REVISE: 说明"),
                mapped=(),
                unmapped_streak=state.unmapped_streak,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        self._save_state(state)
        if self.policy.warn_on_unmapped:
            return DriftReport(
                LEVEL_WARN,
                reason=(f"未映射 {state.unmapped_streak}/{self.policy.unmapped_limit}："
                        f"{unmapped_reason}"),
                mapped=(),
                unmapped_streak=state.unmapped_streak,
                done_when_changes_after_revise=state.done_when_changes_after_revise,
                plan_revision=plan.revision,
            )
        return DriftReport(
            LEVEL_OK,
            reason=(f"未映射 {state.unmapped_streak}/{self.policy.unmapped_limit}："
                    f"{unmapped_reason}"),
            mapped=(),
            unmapped_streak=state.unmapped_streak,
            done_when_changes_after_revise=state.done_when_changes_after_revise,
            plan_revision=plan.revision,
        )

    def unmapped_tasks(self, plan: Plan, tasks: Sequence[Task]) -> tuple[str, ...]:
        state = self.initialize(plan)
        approved = set(state.approved_done_when)
        return tuple(
            task.id for task in tasks
            if not task.done_when or task.done_when not in approved
        )

    # ── REVISE -------------------------------------------------

    def record_revise(self, reason: str, plan_revision: int,
                      plan: Plan | None = None) -> DriftState:
        reason = (reason or "").strip()
        if not reason:
            raise GoalDriftError("REVISE 说明不能为空")
        if not reason.startswith("REVISE:"):
            reason = "REVISE: " + reason
        state = self.load_state()
        if state is None:
            if plan is None:
                if self.store.exists():
                    plan = self.store.load()
                else:
                    raise GoalDriftError("没有 plan，无法初始化 drift state")
            state = self.initialize(plan)
        state.revise_history.append({
            "reason": reason,
            "plan_revision": int(plan_revision),
            "at": datetime.now(timezone.utc).isoformat(),
        })
        state.unmapped_streak = 0
        state.status = "active"
        state.last_warn_key = ""
        self._save_state(state)
        return state

    def reset_human(self, reason: str, plan: Plan) -> DriftState:
        """Explicitly re-project: accept current plan as the new baseline."""
        reason = (reason or "").strip()
        if not reason:
            raise GoalDriftError("重新立项说明不能为空")
        state = self.initialize(plan)
        if state.status != LEVEL_HUMAN:
            raise GoalDriftError("只有 human_reproject_required 状态可以重新立项")
        state.baseline_goal = plan.goal
        state.baseline_done_when = plan.done_when
        state.approved_done_when = plan.done_when
        state.approved_done_when_revision = plan.revision
        state.unmapped_streak = 0
        state.status = "active"
        state.revise_history = []
        state.done_when_changes_after_revise = 0
        state.last_warn_key = ""
        self._save_state(state)
        return state
