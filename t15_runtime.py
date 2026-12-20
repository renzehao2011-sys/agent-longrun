"""Wire real T15 adapters into one runtime object.

This is the glue between agent-pap T9/runner and the T15 planner/executor/
reviewer adapters. It does not itself call a model when ``call`` is injected;
production defaults use agent-pap's llm.call through each adapter.
"""
from __future__ import annotations

import importlib
import os
import pathlib
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from agent_pap import import_agent_pap
from agent_pap_executor import make_agent_pap_executor
from gate_adapter import GateManifest
from plan_state import PlanStore
from planner_adapter import make_initial_planner, make_short_planner
from reviewer_adapter import make_model_reviewer
from t15_driver import T15Driver


DEFAULT_ENV_FILE = "/root/.config/pap/.env"


def load_env_file(path: str | pathlib.Path | None = None) -> pathlib.Path | None:
    """Load KEY=VALUE lines without overriding already-set environment vars."""
    source = pathlib.Path(path or os.environ.get("PAP_ENV_FILE", DEFAULT_ENV_FILE))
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
    slot: str = "v_lean",
    headless: bool = False,
    conn: Any = None,
    use_reviewer: bool = True,
    paths: Sequence[str] | None = None,
    review_mode: str = "every_step",
) -> T15Runtime:
    root_path = pathlib.Path(root)
    import_agent_pap()
    clarify_mod = importlib.import_module("pap.clarify")
    questioner_mod = importlib.import_module("pap.questioner")
    store_mod = importlib.import_module("pap.store")
    if conn is None:
        conn = store_mod.connect(root_path / "app.db")
    initial = make_initial_planner(
        call=call, model=initial_model or model)
    short = make_short_planner(call=call, model=short_model or model)
    executor = make_agent_pap_executor(
        test_path=test_path, paths=paths, call=call,
        model=executor_model or model, slot=slot)
    reviewer = (make_model_reviewer(call=call, model=reviewer_model or model)
                if use_reviewer else None)

    def ask(task, root, *, plan="", gaps=None):
        return questioner_mod.propose_ambiguity(
            task, root, plan=plan, gaps=gaps,
            call=call, model=initial_model or model,
        )

    driver = T15Driver(
        root_path, PlanStore(root_path), manifest, executor,
        reviewer=reviewer, short_planner=short, headless=headless,
        review_mode=review_mode,
    )
    return T15Runtime(
        driver=driver, conn=conn, questioner=ask,
        clarify=clarify_mod.clarify,
        initial_planner=initial, short_planner=short,
    )
