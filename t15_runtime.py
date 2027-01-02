"""Wire real T15 adapters into one runtime object.

This is the glue between workflow T9, the own core runner and the T15
planner/executor/reviewer adapters. It does not itself call a model when
``call`` is injected; production defaults use ``core.llm.call`` through each
adapter.
"""
from __future__ import annotations

import importlib
import os
import pathlib
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from core import llm as core_llm
from core.context_bridge import (
    DEFAULT_CONTEXT_BUDGET,
    DEFAULT_HISTORIAN_KEEP_ENTRIES,
    DEFAULT_HISTORIAN_MIN_ENTRIES,
)
from core.executor import make_step_executor
from core.system import DEFAULT_EXECUTOR_SLOT
from cost_ledger import CostContext, CostLedger, tracked_call
from decision_reviewer import make_model_decision_reviewer
from gate_adapter import GateManifest
from hitl import HitlGate, HitlPolicy, OperationRequest
from hitl_risk_reviewer import make_no_tool_risk_reviewer
from plan_state import PlanStore
from planner_adapter import make_initial_planner, make_short_planner
from reviewer_adapter import make_model_reviewer
from replan_reviewer import make_model_replan_reviewer
from tool_reviewer_adapter import make_auto_reviewer, make_tool_model_reviewer
from independent_reviewer import make_independent_reviewer
from t22_fullauto import FullAutoConfig, T22FullAuto
from t22_reviewer import make_independent_auto_reviewer
from t15_driver import T15Driver
from runtime_log import RuntimeLog

QUESTIONER_MAX_ATTEMPTS = 4


DEFAULT_ENV_FILE = "/root/.config/pap/.env"


def load_env_file(path: str | pathlib.Path | None = None) -> pathlib.Path | None:
    """Load KEY=VALUE lines without overriding already-set environment vars."""
    source = pathlib.Path(path or os.environ.get(
        "AGENT_LONGRUN_ENV_FILE") or os.environ.get(
        "PAP_ENV_FILE", DEFAULT_ENV_FILE))
    if not source.is_file():
        return None
    for raw in source.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:]
        key, sep, value = line.partition("=")
        if not sep or not key.strip():
            continue
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)
    return source


@dataclass
class T15Runtime:
    driver: T15Driver
    conn: Any
    questioner: Callable
    clarify: Callable
    initial_planner: Callable
    short_planner: Callable
    cost_ledger: CostLedger
    cost_context: CostContext
    hitl_gate: Any | None = None

    def prepare(self, task: str, *, confirm: Callable, **kwargs):
        return self.driver.prepare(
            task, questioner=self.questioner, clarifier=self.clarify,
            planner=self.initial_planner, confirm=confirm, conn=self.conn,
            **kwargs,
        )

    def run_step(self):
        return self.driver.run_step()

    def run(self, *, max_steps: int = 1):
        return self.driver.run(max_steps=max_steps)


def build_t15_runtime(
    root: str | pathlib.Path,
    *,
    test_path: str | None = None,
    manifest: GateManifest,
    call: Callable[..., dict] | None = None,
    model: str = "deepseek-flash",
    initial_model: str | None = None,
    short_model: str | None = None,
    executor_model: str | None = None,
    reviewer_model: str | None = None,
    slot: str = DEFAULT_EXECUTOR_SLOT,
    headless: bool = False,
    conn: Any = None,
    use_reviewer: bool = True,
    reviewer_kind: str = "auto",
    paths: Sequence[str] | None = None,
    review_mode: str = "auto",
    cost_ledger: CostLedger | None = None,
    run_id: str | None = None,
    allow_paths: Sequence[str] | None = None,
    allow_signature_change: bool = False,
    historian_model: str | None = None,
    context_window: int | None = None,
    context_budget: int = DEFAULT_CONTEXT_BUDGET,
    historian_min_entries: int = DEFAULT_HISTORIAN_MIN_ENTRIES,
    historian_keep_entries: int = DEFAULT_HISTORIAN_KEEP_ENTRIES,
    max_turns: int = 12,
    hitl_shadow: bool = False,
    hitl_mode: str | None = None,
    hitl_resume: bool = False,
    hitl_risk_reviewer_model: str | None = None,
    full_auto: bool = False,
    full_auto_config: FullAutoConfig | None = None,
    auto_reviewer_model: str | None = None,
    auto_reviewer: Callable[..., Any] | None = None,
    decision_reviewer: Callable[..., Mapping[str, str]] | None = None,
    decision_reviewer_model: str | None = None,
    decision_batch_size: int = 3,
    decision_step_limit: int | None = None,
    decision_artifact_limit: int | None = None,
    replan_reviewer: Callable[[Any], Any] | None = None,
    replan_reviewer_model: str | None = None,
    max_replans: int | None = None,
    max_replan_streak: int | None = None,
) -> T15Runtime:
    root_path = pathlib.Path(root)
    clarify_mod = importlib.import_module("workflow.clarify")
    questioner_mod = importlib.import_module("workflow.questioner")
    store_mod = importlib.import_module("workflow.store")
    if conn is None:
        conn = store_mod.connect(root_path / "app.db")
    if decision_batch_size < 1:
        raise ValueError("decision_batch_size must be >= 1")
    if decision_step_limit is not None and decision_step_limit < 1:
        raise ValueError("decision_step_limit must be >= 1")
    if decision_artifact_limit is not None and decision_artifact_limit < 1:
        raise ValueError("decision_artifact_limit must be >= 1")
    if max_replans is not None and max_replans < 1:
        raise ValueError("max_replans must be >= 1")
    if max_replan_streak is not None and max_replan_streak < 1:
        raise ValueError("max_replan_streak must be >= 1")
    initial_name = initial_model or model
    short_name = short_model or model
    executor_name = executor_model or model
    reviewer_name = reviewer_model or model
    historian_name = historian_model or executor_name
    ledger = cost_ledger or CostLedger(root_path, run_id=run_id)
    context = CostContext()

    def base_call(model_name, *, response_format=None):
        if call is not None:
            return call
        if response_format is None:
            return lambda system, user, budget: core_llm.call(
                model_name, system, user, budget)
        return lambda system, user, budget: core_llm.call(
            model_name, system, user, budget,
            response_format=response_format)

    json_object = {"type": "json_object"}
    risk_reviewer = None
    if hitl_risk_reviewer_model:
        risk_call = tracked_call(
            base_call(
                hitl_risk_reviewer_model, response_format=json_object),
            ledger, "hitl_risk_reviewer", hitl_risk_reviewer_model,
            context)
        risk_reviewer = make_no_tool_risk_reviewer(
            risk_call, hitl_risk_reviewer_model)
    if hitl_mode is not None and hitl_mode not in (
            "off", "shadow", "ask", "auto", "full"):
        raise ValueError(f"unknown hitl_mode: {hitl_mode!r}")
    if hitl_resume and hitl_mode in (None, "off", "shadow"):
        raise ValueError(
            "hitl_resume requires hitl_mode ask/auto/full")
    if hitl_mode in ("ask", "auto", "full"):
        if hitl_resume:
            execution_gate = HitlGate.attach(
                root_path, reviewer=risk_reviewer,
                unattended=headless)
            if execution_gate.mode != hitl_mode:
                raise ValueError(
                    f"active HITL run mode is {execution_gate.mode!r}, "
                    f"not {hitl_mode!r}")
        else:
            execution_gate = HitlGate(
                root_path, mode=hitl_mode,
                policy=HitlPolicy(),
                reviewer=risk_reviewer,
                run_id=getattr(ledger, "run_id", run_id),
                unattended=headless)
    elif hitl_mode == "shadow":
        execution_gate = HitlGate(
            root_path, mode="shadow", policy=HitlPolicy(),
            reviewer=risk_reviewer,
            run_id=getattr(ledger, "run_id", run_id),
            unattended=headless)
    else:
        execution_gate = HitlGate(
            root_path, mode="off",
            run_id=getattr(ledger, "run_id", run_id))

    def authorize_operation(kind: str, params: Any) -> None:
        outcome = execution_gate.require(OperationRequest(
            kind=kind, params=dict(params), actor="executor",
            run_id=execution_gate.run_id,
            side_effect="local", reversible=True,
        ))
        if outcome.status in ("allowed", "shadowed"):
            return
        detail = (
            f"HITL {outcome.status} {outcome.risk}: {outcome.reason}")
        if outcome.request_id:
            detail += f" request_id={outcome.request_id}"
        raise PermissionError(detail)

    initial_call = tracked_call(
        base_call(initial_name, response_format=json_object),
        ledger, "planner", initial_name, context)
    short_call = tracked_call(
        base_call(short_name, response_format=json_object),
        ledger, "short_planner", short_name, context)
    questioner_call = tracked_call(
        base_call(initial_name), ledger, "questioner", initial_name, context)
    executor_call = tracked_call(
        base_call(executor_name), ledger, "executor", executor_name, context)
    reviewer_format = (
        None if reviewer_kind in ("tool", "independent") else json_object)
    reviewer_call = tracked_call(
        base_call(reviewer_name, response_format=reviewer_format),
        ledger, "reviewer", reviewer_name, context)
    if decision_reviewer is None and decision_reviewer_model:
        decision_call = tracked_call(
            base_call(decision_reviewer_model, response_format=json_object),
            ledger, "decision_reviewer", decision_reviewer_model, context)
        decision_reviewer = make_model_decision_reviewer(
            call=decision_call, model=decision_reviewer_model)
    if replan_reviewer is None and replan_reviewer_model:
        replan_call = tracked_call(
            base_call(replan_reviewer_model, response_format=json_object),
            ledger, "replan_reviewer", replan_reviewer_model, context)
        replan_reviewer = make_model_replan_reviewer(
            call=replan_call, model=replan_reviewer_model)
    historian_call = tracked_call(
        base_call(historian_name), ledger, "historian", historian_name, context)

    initial = make_initial_planner(
        call=initial_call, model=initial_name)
    short = make_short_planner(call=short_call, model=short_name)
    executor = make_step_executor(
        test_path=test_path, paths=paths, call=executor_call,
        model=executor_name, slot=slot, allow_paths=allow_paths,
        allow_signature_change=allow_signature_change,
        context_window=context_window,
        context_budget=context_budget,
        historian_call=historian_call,
        historian_min_entries=historian_min_entries,
        historian_keep_entries=historian_keep_entries,
        max_turns=max_turns,
        authorize=authorize_operation)
    if not use_reviewer:
        reviewer = None
    elif reviewer_kind == "model":
        reviewer = make_model_reviewer(
            call=reviewer_call, model=reviewer_name)
    elif reviewer_kind == "tool":
        reviewer = make_tool_model_reviewer(
            call=reviewer_call, model=reviewer_name)
    elif reviewer_kind == "auto":
        reviewer = make_auto_reviewer(
            call=reviewer_call, model=reviewer_name)
    elif reviewer_kind == "independent":
        reviewer = make_independent_reviewer(
            call=reviewer_call, model=reviewer_name)
    else:
        raise ValueError(f"unknown reviewer_kind: {reviewer_kind!r}")

    def ask(task, root, *, plan="", gaps=None, context=None):
        # Model format errors are transient; retry once, never silently
        # treat malformed output as "no ambiguity".
        for attempt in range(QUESTIONER_MAX_ATTEMPTS):
            try:
                return questioner_mod.propose_ambiguity(
                    task, root, plan=plan, gaps=gaps,
                    context=context,
                    call=questioner_call, model=initial_name,
                )
            except questioner_mod.QuestionerOutputError:
                if attempt == QUESTIONER_MAX_ATTEMPTS - 1:
                    raise

    shadow_gate = None
    if hitl_shadow and hitl_mode in (None, "off"):
        shadow_gate = HitlGate(
            root_path, mode="shadow", policy=HitlPolicy(),
            run_id=getattr(ledger, "run_id", run_id),
            unattended=headless)
    full_auto_controller = None
    runtime_log = RuntimeLog(
        root_path, run_id=getattr(ledger, "run_id", run_id))
    auto_config = full_auto_config or FullAutoConfig(enabled=bool(full_auto))
    if full_auto and not auto_config.enabled:
        raise ValueError(
            "full_auto=True requires FullAutoConfig(enabled=True)")
    auto_config.validate()
    if auto_config.enabled:
        auto_model = auto_reviewer_model or reviewer_name
        reviewer_fn = auto_reviewer
        if reviewer_fn is None:
            auto_call = tracked_call(
                base_call(auto_model), ledger, "t22_reviewer",
                auto_model, context)
            reviewer_fn = make_independent_auto_reviewer(
                call=auto_call, model=auto_model)
        full_auto_controller = T22FullAuto(
            root_path, PlanStore(root_path), config=auto_config,
            reviewer=reviewer_fn,
            run_id=getattr(ledger, "run_id", run_id),
            cost_context=context,
            runtime_log=runtime_log)
    driver = T15Driver(
        root_path, PlanStore(root_path), manifest, executor,
        reviewer=reviewer, short_planner=short, headless=headless,
        review_mode=review_mode, cost_ledger=ledger,
        cost_context=context,
        hitl_shadow=shadow_gate,
        full_auto=full_auto_controller,
        runtime_log=runtime_log,
        decision_batch_size=decision_batch_size,
        decision_reviewer=decision_reviewer,
        decision_step_limit=decision_step_limit,
        decision_artifact_limit=decision_artifact_limit,
        replan_reviewer=replan_reviewer,
        max_replans=max_replans,
        max_replan_streak=max_replan_streak,
    )
    if allow_paths:
        driver.store.append_event(
            "executor.allow_paths", actor="runtime",
            data={"allow_paths": list(allow_paths),
                  "paths": list(paths or ())})
        driver.operation_log.record(
            "executor.allow_paths",
            zh=f"显式扩展本次可写路径：{list(allow_paths)}（denylist 仍优先）。",
            en=f"Explicit extra writable paths for this run: {list(allow_paths)}; denylist still wins.",
        )
    return T15Runtime(
        driver=driver, conn=conn, questioner=ask,
        clarify=clarify_mod.clarify,
        initial_planner=initial, short_planner=short,
        cost_ledger=ledger, cost_context=context,
        hitl_gate=execution_gate,
    )
