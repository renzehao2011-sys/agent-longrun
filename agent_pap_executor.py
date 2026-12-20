"""T15 executor backed by agent-pap's public runner entry."""
from __future__ import annotations

import importlib
from typing import Callable, Sequence

from agent_pap import import_agent_pap
from t15_driver import StepOutcome, StepRequest


def make_agent_pap_executor(
    *,
    test_path: str,
    paths: Sequence[str] | None = None,
    model: str = "deepseek-flash",
    slot: str = "v_lean",
    max_turns: int = 6,
    call: Callable[..., dict] | None = None,
    hint: str | None = None,
) -> Callable[[StepRequest], StepOutcome]:
    """Create a T15 step executor using agent-pap runner.drive.

    The injected call is for tests; production defaults to agent-pap llm.call.
    The task title is sent to runner as the step task; test_path is explicit
    because T15 tasks may target different test files.
    """
    root, pap = import_agent_pap()
    compiler = importlib.import_module("pap.compiler")
    llm = importlib.import_module("pap.llm")
    runner = importlib.import_module("pap.runner")
    run_task = importlib.import_module("pap.run_task")
    hint = run_task.HINT if hint is None else hint

    def execute(request: StepRequest) -> StepOutcome:
        task_text = request.task.title.strip() or request.task.id
        ir = compiler.compile_intent(task_text)
        scoped = tuple(paths) if paths is not None else tuple(
            ir.get("scope", {}).get("paths") or ())
        if not scoped:
            raise ValueError("executor 没有路径：task 标题需含源码路径或传 paths")
        ir["scope"]["paths"] = list(scoped)
        mandate = dict(ir["mandate"])
        mandate["intent"] = ir["intent"]
        mandate["scope"] = dict(mandate.get("scope") or {})
        mandate["scope"]["paths"] = list(scoped)
        call_fn = call or (
            lambda system, user, budget: llm.call(
                model, str(system).encode("utf-8"), user, budget))
        result = runner.drive(
            root=request.root, task=task_text + hint,
            ir=ir, mandate=mandate, slot=slot,
            call=call_fn, test_path=test_path,
            model=model, max_turns=max_turns, dry_run=False,
        )
        changed = sorted({
            str(target).split("#", 1)[0]
            for mutation in result.mutations
            for target in (mutation.get("targets") or ())
        })
        if result.ok and not changed:
            # Some valid runner mutations (a full-file code block) do not
            # populate mutation.targets. Keep O4's artifact list honest by
            # falling back to the task's declared scope instead of nuking it.
            changed = list(scoped)
        return StepOutcome(
            ok=result.ok,
            evidence=(f"verify:{result.verify}", f"turns:{len(result.turns)}"),
            changed_paths=tuple(changed),
            tokens_used=result.tokens_out,
            note=result.line(),
        )

    return execute
