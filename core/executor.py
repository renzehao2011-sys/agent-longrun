"""T15 StepRequest adapter backed by the own runner (no vendor imports)."""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Callable, Mapping, Sequence

from core import llm as core_llm
from core.json_protocol import (
    JSON_PROTOCOL_HINT,
    parse_json_response,
)
from core.protocol import PROTOCOL_HINT
from core.context_bridge import (
    ContextBridge,
    DEFAULT_CONTEXT_BUDGET,
    DEFAULT_HISTORIAN_KEEP_ENTRIES,
    DEFAULT_HISTORIAN_MIN_ENTRIES,
)
from core.runner import drive
from core.system import (
    DEFAULT_EXECUTOR_SLOT,
    build_executor_system,
    build_system,
)
from core.worker import (
    DEFAULT_DENYLIST,
    Worker,
    is_test_path,
    normalize_rel,
)
from t15_driver import StepOutcome, StepRequest
from workflow import context as t7_context
from decision_gate import decision_from_dict

_PATH_RE = re.compile(r"[\w./\-]+\.(?:py|json|yaml|yml|md|txt|ts|js|kt)\b")
_WILDCARD = set("*?[")


def _dedupe(items: Sequence[str]) -> tuple[str, ...]:
    out: list[str] = []
    for item in items:
        if item not in out:
            out.append(item)
    return tuple(out)


def _validated_allow_paths(patterns: Sequence[str] | None) -> tuple[str, ...]:
    out: list[str] = []
    for raw in patterns or ():
        try:
            pattern = normalize_rel(str(raw))
        except ValueError as exc:
            raise ValueError(f"allow_path 必须是仓库内相对路径：{raw!r}") from exc
        if pattern not in out:
            out.append(pattern)
    return tuple(out)


def _validate_paths(paths: Sequence[str] | None) -> tuple[str, ...] | None:
    if paths is None:
        return None
    return _dedupe([normalize_rel(str(path)) for path in paths])


def _paths_in(text: str) -> list[str]:
    out = []
    for match in _PATH_RE.findall(text or ""):
        if match.startswith("http"):
            continue
        try:
            rel = normalize_rel(match)
        except ValueError:
            continue
        if rel not in out:
            out.append(rel)
    return out


def _derive_paths(request: StepRequest, explicit: tuple[str, ...] | None) -> tuple[str, ...]:
    if explicit is not None:
        if not explicit:
            raise ValueError("executor 的 paths 为空")
        return explicit
    task = request.task
    candidates = _paths_in(task.title + "\n" + task.done_when)
    if not candidates:
        candidates = _paths_in(request.source_task)
    source_paths = [path for path in candidates if not is_test_path(path)]
    if not source_paths:
        raise ValueError("executor 没有路径：task 标题需含源码路径或传 paths")
    return tuple(source_paths)


def _derive_tests(
    request: StepRequest,
    explicit: tuple[str, ...],
) -> tuple[str, ...]:
    task = request.task
    derived = [
        path for path in _paths_in(
            "\n".join((task.verify, task.done_when, task.title))
        )
        if is_test_path(path)
    ]
    derived = list(_dedupe(derived))
    if derived:
        if explicit and any(path not in derived for path in explicit):
            raise ValueError(
                f"test_path {list(explicit)} 与任务 verify 冲突：{derived}；"
                "多任务请去掉全局 --test，按 task.verify 推导"
            )
        return tuple(derived)
    if explicit:
        return explicit
    raise ValueError("executor 没有 test_path：task.verify/title 未含测试文件")


def _source_context(
    root: pathlib.Path,
    paths: Sequence[str],
    *,
    per_file: int = 4000,
    total: int = 12000,
) -> str:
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
        limit = min(per_file, total - used)
        header = f"## {rel}"
        if limit < len(text):
            header += f"（节选；完整内容用 need: observe {rel}）"
        block = f"{header}\n{text[:limit]}\n"
        blocks.append(block)
        used += len(block)
    return "\n".join(blocks)


def _expand(root: pathlib.Path, patterns: Sequence[str]) -> list[str]:
    out: list[str] = []
    for pattern in patterns:
        if any(ch in pattern for ch in _WILDCARD):
            for path in root.glob(pattern):
                if not path.is_file():
                    continue
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    continue
                if rel not in out:
                    out.append(rel)
        elif pattern not in out:
            out.append(pattern)
    return sorted(out)


def _read_or_none(root: pathlib.Path, rel: str) -> bytes | None:
    path = root / rel
    if not path.is_file():
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


def _snapshot(
    root: pathlib.Path,
    patterns: Sequence[str],
    extra: Sequence[str] = (),
) -> dict[str, bytes | None]:
    rels = sorted(set(_expand(root, patterns)) | set(extra))
    return {rel: _read_or_none(root, rel) for rel in rels}


def make_step_executor(
    *,
    test_path: str | Callable[[StepRequest], str] | None = None,
    test_paths: Sequence[str] | None = None,
    paths: Sequence[str] | None = None,
    allow_paths: Sequence[str] | None = None,
    model: str = "deepseek-flash",
    slot: str = DEFAULT_EXECUTOR_SLOT,
    max_turns: int = 12,
    call: Callable[..., dict] | None = None,
    system: str | bytes | None = None,
    extra_user: str = "",
    budget: int | None = None,
    allow_signature_change: bool = False,
    deny_paths: Sequence[str] | None = None,
    context_window: int | None = None,
    context_budget: int = DEFAULT_CONTEXT_BUDGET,
    pressure_policy=None,
    historian_call: Callable[..., dict] | None = None,
    historian_min_entries: int = DEFAULT_HISTORIAN_MIN_ENTRIES,
    historian_keep_entries: int = DEFAULT_HISTORIAN_KEEP_ENTRIES,
    context_archive_path: str | pathlib.Path | None = None,
    protocol_mode: str = "text",
    response_format: dict[str, Any] | None = None,
    protocol_hint: str | None = None,
    authorize: Callable[[str, Mapping[str, Any]], None] | None = None,
) -> Callable[[StepRequest], StepOutcome]:
    """Build the own T15 executor.

    The model call is injectable for tests; production uses ``core.llm.call``.
    The default system is the role-scoped ``executor_role`` prompt; explicit
    legacy slots (including ``v_lean``) and custom systems remain available
    for reproduction and AB.
    """
    explicit_paths = _validate_paths(paths)
    extra_allow = _validated_allow_paths(allow_paths)
    explicit_tests = _validate_paths(
        test_paths if test_paths is not None else (
            (test_path,) if isinstance(test_path, str) and test_path else None
        )
    )
    if callable(test_path):
        static_test = test_path
    else:
        static_test = None
    if system is None:
        if slot == DEFAULT_EXECUTOR_SLOT:
            system_text = build_executor_system().decode("utf-8")
        else:
            system_text = build_system(slot).decode("utf-8")
    else:
        system_text = (
            system.decode("utf-8", "replace") if isinstance(system, bytes)
            else str(system)
        )
    deny = tuple(deny_paths) if deny_paths is not None else DEFAULT_DENYLIST
    if protocol_mode not in ("text", "json"):
        raise ValueError("protocol_mode must be text or json")
    protocol_hint = protocol_hint or (
        PROTOCOL_HINT if protocol_mode == "text" else JSON_PROTOCOL_HINT)
    response_parser = None if protocol_mode == "text" else parse_json_response
    call_fn = call or (
        lambda sys_text, user_text, turn_budget: core_llm.call(
            model, sys_text, user_text, turn_budget,
            response_format=response_format,
        )
    )

    def execute(request: StepRequest) -> StepOutcome:
        root = pathlib.Path(request.root).resolve()
        scope = _derive_paths(request, explicit_paths)
        dynamic_test = ""
        if callable(static_test):
            dynamic_test = static_test(request)
        explicit = explicit_tests
        if dynamic_test:
            explicit = _dedupe((*explicit, normalize_rel(dynamic_test)))
        tests = _derive_tests(request, explicit)
        writable = _dedupe((*scope, *extra_allow))

        task_text = request.task.title.strip() or request.task.id
        if request.task.done_when:
            task_text += "\n验收判据：" + request.task.done_when
        if request.task.verify:
            task_text += "\n验收命令：" + request.task.verify
        if request.source_task:
            task_text += (
                "\n\n原始任务与验收契约（只作为验收字段/标签/接口名的逐字参考；"
                "当前只实现本 task.title+done_when 对应的部分，不要实现其它子任务）：\n"
                + request.source_task
            )
        if request.requirements:
            task_text += (
                "\n\n已确认的需求回答（必须遵守）：\n"
                + json.dumps(
                    request.requirements, ensure_ascii=False, indent=2)
            )
        context = _source_context(root, scope)
        if context:
            task_text += f"\n\n当前目标文件内容（只读参考）：\n{context}"

        pre = _snapshot(root, writable)
        worker = Worker(
            root, writable, deny_patterns=deny, authorize=authorize)
        archive_path = (
            pathlib.Path(context_archive_path)
            if context_archive_path is not None
            else root / "context.archive.json"
        )
        if not archive_path.is_absolute():
            archive_path = root / archive_path
        archive = (
            t7_context.ContextArchive.load(archive_path)
            if archive_path.is_file() else None
        )
        bridge = ContextBridge(
            archive,
            context_window=context_window,
            context_budget=context_budget,
            pressure_policy=pressure_policy,
            historian_call=historian_call,
            historian_min_entries=historian_min_entries,
            historian_keep_entries=historian_keep_entries,
        )
        try:
            result = drive(
                root=root,
                task=task_text,
                writable_patterns=writable,
                test_paths=tests,
                system=system_text,
                call=call_fn,
                model=model,
                max_turns=max_turns,
                budget=budget,
                worker=worker,
                allow_signature_change=allow_signature_change,
                require_change=True,
                context_bridge=bridge,
                retention_signals=request.retention_signals,
                protocol_hint=protocol_hint,
                response_parser=response_parser,
                extra_user=extra_user,
            )
        finally:
            if (bridge.archive.entries() or bridge.archive.compartments()
                    or archive_path.exists()):
                bridge.archive.save(archive_path)
        post = _snapshot(root, writable, extra=pre.keys())
        all_paths = sorted(set(pre) | set(post))
        changed = tuple(
            rel for rel in all_paths if pre.get(rel) != post.get(rel)
        )
        # 只保存真正改动的文件，避免后续任务修改同一 allowlist 内其它文件时
        # 造成 rollback_tasks 的假冲突。
        pre_images = tuple((rel, pre.get(rel)) for rel in changed)
        post_images = tuple((rel, post.get(rel)) for rel in changed)
        ok = result.ok and bool(changed)
        note = result.line()
        if result.ok and not changed:
            ok = False
            note += " E_NO_DIFF (no net file change)"
        decisions: list[Any] = []
        seen_decisions: dict[str, Any] = {}
        decision_error = ""
        try:
            for raw in getattr(result, "decisions", ()):
                record = decision_from_dict(raw)
                if record.id in seen_decisions:
                    if seen_decisions[record.id] != record:
                        raise ValueError(
                            f"conflicting duplicate decision id {record.id}")
                    continue
                seen_decisions[record.id] = record
                decisions.append(record)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            decision_error = f"E_BAD_DECISION {exc}"
            ok = False
            note += " " + decision_error
        context_evidence = (
            f"context:entries={len(bridge.archive.entries())},"
            f"compartments={len(bridge.archive.compartments())}"
        )
        if bridge.historian_runs:
            context_evidence += f",historian={len(bridge.historian_runs)}"
        if result.context_bands:
            context_evidence += (
                ",pressure=" + "/".join(result.context_bands)
            )
        return StepOutcome(
            ok=ok,
            evidence=(
                f"verify:{result.verify}",
                f"turns:{result.calls}",
                f"calls:{result.calls}",
                f"tests:{','.join(tests)}",
                context_evidence,
            ),
            changed_paths=changed,
            tokens_used=result.tokens_out,
            turn_tokens=tuple(result.turn_tokens),
            calls=result.calls,
            turn_kinds=tuple(turn.kind for turn in result.turns),
            aborted=result.aborted or (
                "E_BAD_DECISION" if decision_error else ""),
            pre_images=pre_images,
            post_images=post_images,
            note=note,
            decisions=tuple(decisions),
        )

    return execute
