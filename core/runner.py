"""Multi-turn loop for the own protocol and workspace executor."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from core.context_bridge import ContextBridge
from core.protocol import (
    Mutate,
    Observe,
    ProtocolError,
    PROTOCOL_HINT,
    Replace,
    parse_response,
)
from core.worker import Observation, Worker


@dataclass
class Turn:
    n: int
    kind: str
    verify: str = ""
    detail: str = ""
    applied: bool = False
    changed: bool = False


@dataclass
class Result:
    turns: list[Turn] = field(default_factory=list)
    verify: str = "FAIL(E_NO_RUN)"
    aborted: str = ""
    mutations: list[dict] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    turn_tokens: list[int] = field(default_factory=list)
    calls: int = 0
    last_note: str = ""
    context_pressure: list[float] = field(default_factory=list)
    context_bands: list[str] = field(default_factory=list)
    context_reclaimed: list[int] = field(default_factory=list)
    context_omitted: list[list[str]] = field(default_factory=list)
    historian_runs: list[dict[str, Any]] = field(default_factory=list)
    decisions: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.verify.startswith("PASS") and not self.aborted

    def line(self) -> str:
        kinds = ",".join(turn.kind for turn in self.turns) or "-"
        return (
            f"events={len(self.turns)} [{kinds}] calls={self.calls} "
            f"verify={self.verify}"
            + (f" abort={self.aborted}" if self.aborted else "")
        )


def _observation_dict(obs: Observation) -> dict[str, Any]:
    data: dict[str, Any] = {
        "exists": obs.exists,
        "sha": obs.sha,
        "size": obs.size,
        "lines": obs.lines,
    }
    if obs.anchors:
        data["anchors"] = obs.anchors
    if obs.note:
        data["note"] = obs.note
    return data


def _observation_source(worker: Worker, obs: Observation) -> str | None:
    """Return raw source text to archive (small-file text or file contents)."""
    if obs.text:
        return obs.text
    if not obs.exists:
        return None
    path = worker.root / obs.target
    try:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return None


def _build_user(
    *,
    task: str,
    writable: tuple[str, ...],
    test_paths: tuple[str, ...],
    obs_state: dict[str, dict[str, Any]],
    last_verify: dict[str, Any] | None,
    error: str,
    refuse: str,
    extra_user: str,
    big_files: tuple[str, ...] = (),
    context: dict[str, Any] | None = None,
    protocol_hint: str = PROTOCOL_HINT,
) -> str:
    lines = ["# TASK"]
    if task.strip():
        lines.append(task.strip())
    lines.append("writable=" + json.dumps(sorted(writable), ensure_ascii=False))
    lines.append("tests=" + json.dumps(list(test_paths), ensure_ascii=False))
    if obs_state:
        lines.append(
            "obs=" + json.dumps(obs_state, ensure_ascii=False, sort_keys=True)
        )
        lines.append(
            "observed=" + json.dumps(sorted(obs_state), ensure_ascii=False)
        )
    if big_files:
        lines.append(
            "no_replace="
            + json.dumps(list(big_files), ensure_ascii=False)
            + "（这些文件禁止整份 replace；请用函数级或变量级 mut）"
        )
    context = context or {}
    if context.get("entries"):
        lines.append(
            "# 已观察内容（context_entries 里的 text 是完整源码，已读取；"
            "不要对已给出的目标重复 need: observe）"
        )
        lines.append(
            "context_entries="
            + json.dumps(context["entries"], ensure_ascii=False)
        )
    if context.get("compartments"):
        lines.append("# 上下文摘要\n" + str(context["compartments"]))
    if context.get("compartment_expansions"):
        lines.append(
            "context_compartment_expansions="
            + json.dumps(context["compartment_expansions"], ensure_ascii=False)
        )
    if context.get("omitted"):
        lines.append(
            "omitted=" + json.dumps(context["omitted"], ensure_ascii=False)
        )
    if last_verify:
        lines.append("verify=" + json.dumps(last_verify, ensure_ascii=False, sort_keys=True))
    if error:
        lines.append("error=" + str(error))
    if refuse:
        lines.append(
            f"refuse=已观察 {refuse} 达到上限，本轮禁止再观察这些目标；"
            "完整内容已在 context_entries 中；必须修改文件或明确说明做不了。"
        )
    if extra_user.strip():
        lines.append(extra_user.strip())
    lines.append(protocol_hint.rstrip())
    return "\n".join(lines) + "\n"


def _big_writable_files(root, writable: tuple[str, ...], limit: int) -> tuple[str, ...]:
    out: list[str] = []
    for pattern in writable:
        if any(ch in pattern for ch in "*?["):
            paths = list(root.glob(pattern))
        else:
            paths = [root / pattern]
        for path in paths:
            if not path.is_file():
                continue
            try:
                lines = len(path.read_text(encoding="utf-8").splitlines())
            except (OSError, UnicodeDecodeError):
                continue
            if lines <= limit:
                continue
            try:
                rel = path.relative_to(root).as_posix()
            except ValueError:
                continue
            if rel not in out:
                out.append(rel)
    return tuple(sorted(out))


def drive(
    *,
    root,
    task: str,
    writable_patterns: list[str] | tuple[str, ...],
    test_paths: list[str] | tuple[str, ...],
    system: str | bytes,
    call: Callable[..., dict],
    model: str = "deepseek-flash",
    max_turns: int = 12,
    budget: int | None = None,
    worker: Worker | None = None,
    allow_signature_change: bool = False,
    require_change: bool = True,
    max_format_retries: int = 2,
    max_empty_streak: int = 3,
    max_bad_retries: int = 5,
    max_observe_per_target: int = 2,
    max_truncated_retries: int = 2,
    max_output_budget: int = 24000,
    extra_user: str = "",
    context_bridge: ContextBridge | None = None,
    retention_signals: Any = None,
    protocol_hint: str | None = None,
    response_parser: Callable[[str], Any] | None = None,
) -> Result:
    """Run the model/executor loop until verify passes or a limit hits."""
    if not test_paths:
        raise ValueError("runner 需要至少一个测试文件")
    writable = tuple(str(p).replace("\\", "/") for p in writable_patterns)
    tests = tuple(str(p) for p in test_paths)
    worker = worker or Worker(root, writable)
    big_files = _big_writable_files(
        worker.root, writable, worker.big_file_lines)
    bridge = context_bridge or ContextBridge()
    if retention_signals is not None:
        bridge.apply_retention(retention_signals)
    response_parser = response_parser or parse_response
    system_text = (
        system.decode("utf-8", "replace") if isinstance(system, (bytes, bytearray))
        else str(system)
    )
    res = Result()
    obs_state: dict[str, dict[str, Any]] = {}
    observe_counts: dict[str, int] = {}
    last_verify: dict[str, Any] | None = None
    last_error = ""
    refuse = ""
    empty_streak = 0
    bad_retries = 0
    format_streak = 0
    changed_total = False
    budget = int(budget) if budget is not None else 8000
    max_output_budget = max(int(max_output_budget), budget)
    truncated_retries = 0

    def finish() -> Result:
        if res.aborted == "E_MAX_TURNS" and res.verify == "FAIL(E_NO_RUN)":
            res.verify = "FAIL(E_MAX_TURNS)"
        res.context_pressure = list(bridge.pressure_percent)
        res.context_bands = list(bridge.pressure_bands)
        res.context_reclaimed = list(bridge.reclaimed)
        res.context_omitted = [list(item) for item in bridge.omitted_history]
        res.historian_runs = list(bridge.historian_runs)
        return res

    for n in range(1, max_turns + 1):
        context_payload = bridge.begin_turn()
        user = _build_user(
            task=task,
            writable=writable,
            test_paths=tests,
            obs_state=obs_state,
            big_files=big_files,
            last_verify=last_verify,
            error=last_error,
            refuse=refuse,
            extra_user=extra_user,
            context=context_payload,
            protocol_hint=protocol_hint or PROTOCOL_HINT,
        )
        out = call(system_text, user, budget)
        res.calls += 1
        finish_reason = str((out or {}).get("finish_reason", "") or "")
        reasoning_tokens = int((out or {}).get("reasoning_tokens", 0) or 0)
        tokens_in = int((out or {}).get("tokens_in", 0) or 0)
        tokens_out = int((out or {}).get("tokens_out", 0) or 0)
        res.tokens_in += tokens_in
        res.tokens_out += tokens_out
        res.turn_tokens.append(tokens_out)
        bridge.record_usage(tokens_in)
        text = str((out or {}).get("text", ""))
        last_error = ""
        refuse = ""

        if finish_reason == "length":
            truncated_retries += 1
            res.turns.append(Turn(
                n, "truncated",
                detail=(
                    f"finish_reason=length reasoning_tokens={reasoning_tokens} "
                    f"budget={budget}"
                ),
            ))
            last_error = (
                "上轮输出被 max_tokens 截断（finish_reason=length，"
                f"reasoning_tokens={reasoning_tokens}）；"
                "请压缩推理，只输出一个最小三区信封，只改一个函数或给出更小 diff。"
            )
            if truncated_retries > max_truncated_retries:
                res.aborted = "E_OUTPUT_TRUNCATED"
                res.verify = "FAIL(E_OUTPUT_TRUNCATED)"
                return finish()
            budget = min(
                max_output_budget,
                max(budget * 2, budget + 8000),
            )
            continue

        try:
            response = response_parser(text)
        except ProtocolError as exc:
            format_streak += 1
            res.turns.append(Turn(n, "fmt_error", detail=f"{exc.code}: {exc}"))
            last_error = f"{exc.code}: {exc}"
            if format_streak > max_format_retries:
                res.aborted = exc.code
                res.verify = f"FAIL({exc.code})"
                return finish()
            continue
        format_streak = 0
        res.last_note = response.note
        decisions = getattr(response, "decisions", ())
        if decisions:
            res.decisions.extend(dict(item) for item in decisions)

        writes = [
            action for action in response.actions
            if isinstance(action, (Mutate, Replace))
        ]
        observes = [action for action in response.actions if isinstance(action, Observe)]

        if response.status in ("fail", "need") and not writes and not observes:
            code = "E_MODEL_FAIL" if response.status == "fail" else "E_MODEL_NEED"
            res.aborted = code
            res.verify = f"FAIL({code})"
            res.turns.append(Turn(n, "model_" + response.status, detail=response.note))
            return finish()

        if writes:
            progressed = False
            for action in writes:
                if isinstance(action, Replace):
                    try:
                        target = worker.rel(action.path)
                        path = worker.root / target
                        if path.exists() and len(
                            path.read_text(encoding="utf-8", errors="replace").splitlines()
                        ) > worker.big_file_lines:
                            last_error = (
                                f"{target} 超过 {worker.big_file_lines} 行，禁止整份重写；"
                                "请用 - mut: path#/func 与函数代码块。"
                            )
                            res.turns.append(Turn(n, "rejected_big_rewrite", detail=last_error))
                            continue
                        if not response.code:
                            last_error = "replace 缺少代码块。"
                            res.turns.append(Turn(n, "no_code", detail=last_error))
                            continue
                        result = worker.act(target, response.code)
                    except PermissionError as exc:
                        res.aborted = "E_NOT_ALLOWED"
                        detail = " ".join(str(exc).split())[:300]
                        res.verify = (
                            "FAIL(E_NOT_ALLOWED): " + detail
                            if detail else "FAIL(E_NOT_ALLOWED)")
                        return finish()
                    except (ValueError, OSError) as exc:
                        last_error = str(exc)
                        bad_retries += 1
                        res.turns.append(Turn(n, "bad_source_retry", detail=last_error[:150]))
                        if bad_retries > max_bad_retries:
                            res.aborted = "E_BAD_SOURCE"
                            res.verify = "FAIL(E_BAD_SOURCE)"
                            return finish()
                        continue
                    progressed = True
                    changed = bool(result.get("changed"))
                    changed_total = changed_total or changed
                    res.mutations.append({
                        "turn": n, "action": "replace", "path": target,
                        "changed": changed,
                    })
                    res.turns.append(Turn(
                        n, "mutate", applied=True, changed=changed,
                        detail=f"replace {target} {result.get('stat', '')}",
                    ))
                    continue

                assert isinstance(action, Mutate)
                if action.kind == "json":
                    try:
                        result = worker.json_pointer_set(
                            action.path, action.target, action.value
                        )
                    except PermissionError as exc:
                        res.aborted = "E_NOT_ALLOWED"
                        detail = " ".join(str(exc).split())[:300]
                        res.verify = (
                            "FAIL(E_NOT_ALLOWED): " + detail
                            if detail else "FAIL(E_NOT_ALLOWED)")
                        return finish()
                    except (ValueError, OSError) as exc:
                        last_error = str(exc)
                        bad_retries += 1
                        res.turns.append(Turn(n, "bad_json", detail=last_error[:150]))
                        if bad_retries > max_bad_retries:
                            res.aborted = "E_BAD_JSON"
                            res.verify = "FAIL(E_BAD_JSON)"
                            return finish()
                        continue
                    progressed = True
                    changed = bool(result.get("changed"))
                    changed_total = changed_total or changed
                    res.mutations.append({
                        "turn": n, "action": "json_set", "path": action.path,
                        "pointer": action.target, "changed": changed,
                    })
                    res.turns.append(Turn(
                        n, "mutate", applied=True, changed=changed,
                        detail=f"json {action.path}#{action.target}",
                    ))
                    continue

                if not response.code:
                    last_error = (
                        f"{action.path}#{action.target} 收到 mut 但没有代码块；"
                        "请把对应代码放进 ```python 块。"
                    )
                    res.turns.append(Turn(n, "no_code", detail=last_error))
                    continue
                try:
                    if action.kind == "docstring":
                        result = worker.set_docstring(
                            action.path, action.target, response.code
                        )
                        kind = "mutate_doc"
                    else:
                        result = worker.replace_function(
                            action.path, action.target, response.code,
                            allow_signature_change=allow_signature_change,
                        )
                        kind = "mutate"
                except PermissionError as exc:
                    res.aborted = "E_NOT_ALLOWED"
                    detail = " ".join(str(exc).split())[:300]
                    res.verify = (
                        "FAIL(E_NOT_ALLOWED): " + detail
                        if detail else "FAIL(E_NOT_ALLOWED)")
                    return finish()
                except FileNotFoundError as exc:
                    last_error = f"目标文件不存在：{exc}"
                    res.turns.append(Turn(n, "no_target", detail=last_error))
                    empty_streak += 1
                    continue
                except KeyError as exc:
                    last_error = f"目标函数不存在：{exc}"
                    res.turns.append(Turn(n, "no_such_func", detail=last_error))
                    empty_streak += 1
                    continue
                except (ValueError, OSError) as exc:
                    last_error = str(exc)
                    bad_retries += 1
                    res.turns.append(Turn(
                        n, "bad_source_retry",
                        detail=f"{last_error[:150]}（第 {bad_retries} 次）",
                    ))
                    if bad_retries > max_bad_retries:
                        res.aborted = "E_BAD_SOURCE"
                        res.verify = "FAIL(E_BAD_SOURCE)"
                        return finish()
                    continue
                progressed = True
                changed = bool(result.get("changed"))
                changed_total = changed_total or changed
                res.mutations.append({
                    "turn": n,
                    "action": "docstring" if action.kind == "docstring" else "function",
                    "path": action.path, "target": action.target,
                    "changed": changed,
                })
                res.turns.append(Turn(
                    n, kind, applied=True, changed=changed,
                    detail=f"{action.path}#{action.target} {result.get('stat', '')}",
                ))

            if not progressed:
                empty_streak += 1
                if empty_streak >= max_empty_streak:
                    res.aborted = "E_EMPTY_DELTA"
                    res.verify = "FAIL(E_EMPTY_DELTA)"
                    return finish()
                continue

            verify = worker.verify(list(tests))
            res.verify = verify.verdict
            last_verify = {
                "verdict": verify.verdict,
                "detail": verify.detail,
                "tests": list(verify.tests),
            }
            res.turns.append(Turn(
                n, "verify", verify=verify.verdict, detail=verify.detail,
                applied=True, changed=changed_total,
            ))
            if verify.ok:
                if require_change and not changed_total:
                    res.aborted = "E_NO_DIFF"
                    res.verify = "FAIL(E_NO_DIFF)"
                    return finish()
                return finish()
            bad_retries = 0
            empty_streak = 0
            continue

        if observes:
            refused = False
            refused_targets: list[str] = []
            for action in observes:
                target = action.target
                if ContextBridge.is_pointer(target):
                    if bridge.expand_pointer(target):
                        res.turns.append(Turn(
                            n, "observe", detail=f"expand {target}",
                        ))
                    else:
                        last_error = f"上下文指针不可用：{target}"
                        res.turns.append(Turn(
                            n, "observe_error", detail=last_error,
                        ))
                    continue
                count = observe_counts.get(target, 0) + 1
                observe_counts[target] = count
                if count > max_observe_per_target:
                    if count > 2 * max_observe_per_target:
                        res.aborted = "E_OBSERVE_LOOP"
                        res.verify = "FAIL(E_OBSERVE_LOOP)"
                        return finish()
                    refused = True
                    if target not in refused_targets:
                        refused_targets.append(target)
                    res.turns.append(Turn(
                        n, "observe_refused",
                        detail=f"{target} 已观察 {count - 1} 次，不再观察",
                    ))
                    continue
                try:
                    observation = worker.observe(target, detail=count > 1)
                except PermissionError as exc:
                    res.aborted = "E_NOT_ALLOWED"
                    detail = " ".join(str(exc).split())[:300]
                    res.verify = (
                        "FAIL(E_NOT_ALLOWED): " + detail
                        if detail else "FAIL(E_NOT_ALLOWED)")
                    return finish()
                meta = _observation_dict(observation)
                source = _observation_source(worker, observation)
                obs_state[target] = bridge.observe(
                    target, source, meta=meta)
                res.turns.append(Turn(
                    n, "observe", detail=f"{target} exists={observation.exists}",
                ))
            if refused_targets:
                refuse = "、".join(refused_targets)
            bridge.maybe_compact()
            if not refused:
                empty_streak = 0
            continue

        # Parser rejects ok/partial without actions, and fail/need without
        # actions returned above; this is a defensive fallback.
        empty_streak += 1
        res.turns.append(Turn(n, "empty", detail="无行动"))
        if empty_streak >= max_empty_streak:
            res.aborted = "E_EMPTY_DELTA"
            res.verify = "FAIL(E_EMPTY_DELTA)"
            return finish()

    res.aborted = "E_MAX_TURNS"
    return finish()
