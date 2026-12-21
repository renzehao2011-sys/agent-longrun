"""T15 executor backed by agent-pap's public runner entry."""
from __future__ import annotations

import importlib
import pathlib
import re
from typing import Callable, Sequence

from agent_pap import import_agent_pap
from t15_driver import StepOutcome, StepRequest


def _source_context(root, paths, *, per_file: int = 4000,
                    total: int = 12000) -> str:
    blocks = []
    used = 0
    for rel in paths:
        path = root / rel
        if not path.is_file() or used >= total:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        block = f"## {rel}\n{text[:min(per_file, total - used)]}\n"
        blocks.append(block)
        used += len(block)
    return "\n".join(blocks)


def _read_or_none(root, rel):
    path = root / rel
    if not path.is_file():
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


def _validated_allow_paths(patterns: Sequence[str] | None) -> tuple[str, ...]:
    out: list[str] = []
    for raw in patterns or ():
        pattern = str(raw).strip()
        if (not pattern or pattern.startswith("/")
                or ".." in pathlib.PurePosixPath(pattern).parts):
            raise ValueError(f"allow_path 必须是仓库内相对路径：{raw!r}")
        if pattern not in out:
            out.append(pattern)
    return tuple(out)


def make_agent_pap_executor(
    *,
    test_path: str | Callable[[StepRequest], str] | None = None,
    paths: Sequence[str] | None = None,
    allow_paths: Sequence[str] | None = None,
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
    executor_mod = importlib.import_module("pap.executor")
    base_allow = tuple(executor_mod.ALLOW)
    extra_allow = _validated_allow_paths(allow_paths)
    hint = run_task.HINT if hint is None else hint

    def execute(request: StepRequest) -> StepOutcome:
        task_text = request.task.title.strip() or request.task.id
        if request.task.done_when:
            task_text += "\n验收判据：" + request.task.done_when
        if request.source_task:
            task_text += (
                "\n\n原始任务与验收契约（只作为验收字段/标签/接口名的逐字参考；"
                "当前只实现本 task.title+done_when 对应的部分，不要实现其它子任务）：\n"
                + request.source_task
            )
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
        if extra_allow:
            mandate["allowlist"] = list(
                dict.fromkeys((*base_allow, *extra_allow)))
        candidate = (test_path(request) if callable(test_path)
                     else (test_path or ""))
        if not candidate:
            evidence_text = " ".join((
                request.task.verify, request.task.done_when,
                request.task.title,
            ))
            found_paths = [item for item in re.findall(
                r"[\w./-]+\.py", evidence_text)
                if (request.root / item).is_file()]
            tests = [item for item in found_paths if "test" in item.lower()]
            if len(tests) > 1:
                title = request.task.title.lower()
                def _score(test_path: str) -> int:
                    stem = pathlib.PurePosixPath(test_path).stem.lower()
                    tokens = [part for part in re.split(r"[_\W]+", stem)
                              if len(part) >= 3 and part != "test"]
                    return sum(part in title for part in tokens)
                tests = sorted(tests, key=_score, reverse=True)
            candidate = (tests or found_paths or [""])[0]
        task_tests = [
            item for item in re.findall(
                r"[\w./-]+\.py",
                " ".join((request.task.verify, request.task.done_when,
                          request.task.title)))
            if "test" in item.lower()
        ]
        if candidate and task_tests and candidate not in task_tests:
            raise ValueError(
                f"test_path {candidate} 与任务 verify 冲突：{task_tests}；"
                "多任务请去掉全局 --test，按 task.verify 推导")
        if not candidate:
            raise ValueError("executor 没有 test_path：task.verify/title 未含测试文件")
        pre_images = tuple(
            (rel, _read_or_none(request.root, rel)) for rel in scoped)
        context = _source_context(request.root, scoped)
        runner_task = task_text
        if context:
            runner_task += f"\n\n当前目标文件内容（只读参考）：\n{context}"
        call_fn = call or (
            lambda system, user, budget: llm.call(
                model, str(system).encode("utf-8"), user, budget))
        result = runner.drive(
            root=request.root, task=runner_task + hint,
            ir=ir, mandate=mandate, slot=slot,
            call=call_fn, test_path=candidate,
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
        post_images = tuple(
            (rel, _read_or_none(request.root, rel)) for rel in scoped)
        return StepOutcome(
            ok=result.ok,
            evidence=(f"verify:{result.verify}", f"turns:{len(result.turns)}"),
            changed_paths=tuple(changed),
            tokens_used=result.tokens_out,
            pre_images=pre_images,
            post_images=post_images,
            note=result.line(),
        )

    return execute
