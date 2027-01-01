"""Independent-process, read-only O4 reviewer.

The parent takes a snapshot of the review root, starts this same file as a
separate Python process, and proxies model calls back to the parent so model
credentials and cost accounting stay in the parent. The worker owns the tool
loop, sees only the snapshot, has no write tool, and must return a
checkpoint-review-v1 report. Any worker, protocol, or timeout failure is
fail-closed.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from dataclasses import asdict
from typing import Any, Callable, Mapping

from checkpoint_review import (
    ReviewRequest,
    ReviewValidationError,
    validate_review_report,
)
from gate_adapter import GateResult, LayerResult
from reviewer_adapter import ReviewerOutputError, default_model_call
from tool_reviewer_adapter import make_tool_model_reviewer

DEFAULT_REVIEW_TIMEOUT_S = 600.0

_SNAPSHOT_IGNORE = (
    ".git", "__pycache__", ".pytest_cache", "*.pyc", ".venv", "node_modules",
)


class IndependentReviewerError(ReviewerOutputError):
    """The independent review process failed, timed out, or returned bad data."""


def _snapshot(source: pathlib.Path, target: pathlib.Path) -> None:
    if not source.is_dir():
        raise IndependentReviewerError(
            f"review root is not a directory: {source}")
    try:
        shutil.copytree(
            source, target, symlinks=True,
            ignore=shutil.ignore_patterns(*_SNAPSHOT_IGNORE),
        )
    except OSError as exc:
        raise IndependentReviewerError(
            f"cannot snapshot review root: {type(exc).__name__}: {exc}") from exc


def _worker_env() -> dict[str, str]:
    """Keep the worker credential-free; model calls are proxied by the parent."""
    allowed = {
        "PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TEMP",
        "TMP", "SYSTEMROOT", "PATHEXT",
    }
    env = {
        key: value for key, value in os.environ.items()
        if key in allowed or key.startswith("PYTHON")
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _request_payload(request: ReviewRequest, root: pathlib.Path) -> dict:
    return {
        "root": str(root),
        "node_id": request.node_id,
        "node_kind": request.node_kind,
        "plan_revision": int(request.plan_revision),
        "layer": request.layer,
        "trigger": request.trigger,
        "changed_paths": list(request.changed_paths),
        "evidence_paths": list(request.evidence_paths),
        "context_paths": list(request.context_paths),
        "task_context": request.task_context,
        "review_id": request.review_id,
        "gate": {
            "layer": request.gate.layer,
            "requires_review": bool(request.gate.requires_review),
            "results": [asdict(result) for result in request.gate.results],
        },
    }


def _request_from_payload(payload: Mapping[str, Any]) -> ReviewRequest:
    gate_payload = dict(payload.get("gate") or {})
    results = []
    for raw in gate_payload.get("results") or ():
        data = dict(raw)
        if "command" in data:
            data["command"] = tuple(data["command"])
        if "scope" in data:
            data["scope"] = tuple(data["scope"])
        results.append(GateResult(**data))
    return ReviewRequest(
        root=pathlib.Path(str(payload["root"])),
        node_id=str(payload.get("node_id") or ""),
        node_kind=str(payload.get("node_kind") or ""),
        plan_revision=int(payload.get("plan_revision") or 0),
        layer=str(payload.get("layer") or ""),
        trigger=str(payload.get("trigger") or ""),
        gate=LayerResult(
            layer=str(gate_payload.get("layer") or ""),
            requires_review=bool(gate_payload.get("requires_review")),
            results=tuple(results),
        ),
        changed_paths=tuple(payload.get("changed_paths") or ()),
        evidence_paths=tuple(payload.get("evidence_paths") or ()),
        context_paths=tuple(payload.get("context_paths") or ()),
        task_context=str(payload.get("task_context") or ""),
        review_id=str(payload.get("review_id") or ""),
    )


def _response_payload(result: Any) -> dict:
    if isinstance(result, Mapping):
        response: dict[str, Any] = {}
        for key in ("text", "finish_reason", "tokens_in", "tokens_out"):
            value = result.get(key)
            if isinstance(value, (str, int, float, bool)) or value is None:
                response[key] = value
        if "text" not in response:
            response["text"] = str(result.get("text", ""))
        return response
    return {"text": str(result)}


def _write_message(message: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _worker_model_call(system: str, user: str, budget: int) -> dict:
    _write_message({
        "type": "model_call",
        "system": system,
        "user": user,
        "budget": int(budget),
    })
    line = sys.stdin.readline()
    if not line:
        raise IndependentReviewerError("parent closed during model call")
    try:
        message = json.loads(line)
    except json.JSONDecodeError as exc:
        raise IndependentReviewerError(
            f"invalid parent model response: {exc.msg}") from exc
    if not isinstance(message, dict):
        raise IndependentReviewerError("parent model response must be an object")
    if message.get("type") == "model_error":
        raise IndependentReviewerError(
            str(message.get("error") or "parent model call failed"))
    if message.get("type") != "model_response":
        raise IndependentReviewerError("unexpected parent message")
    response = message.get("response")
    if not isinstance(response, dict):
        raise IndependentReviewerError("model response must be an object")
    return response


def _worker_main() -> int:
    try:
        line = sys.stdin.readline()
        if not line:
            return 2
        payload = json.loads(line)
        if not isinstance(payload, dict):
            raise IndependentReviewerError("review request must be an object")
        request = _request_from_payload(payload)
        reviewer = make_tool_model_reviewer(
            call=_worker_model_call,
            max_tokens=int(payload.get("max_tokens") or 2500),
            max_turns=int(payload.get("max_turns") or 6),
            max_tool_calls=int(payload.get("max_tool_calls") or 12),
            toolbox_kwargs=payload.get("toolbox_kwargs") or None,
        )
        report = reviewer(request)
        _write_message({"type": "report", "report": report})
        return 0
    except Exception as exc:  # noqa: BLE001 - worker must fail closed
        try:
            _write_message({
                "type": "error",
                "error": f"{type(exc).__name__}: {exc}",
            })
        except Exception:
            pass
        return 1


def _kill_process_group(process: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        else:
            process.kill()
    except (OSError, ProcessLookupError, PermissionError):
        try:
            process.kill()
        except OSError:
            pass


def _read_stderr(process: subprocess.Popen) -> str:
    try:
        if process.stderr is None:
            return ""
        return process.stderr.read()[-2000:]
    except (OSError, ValueError):
        return ""


def _close_worker(process: subprocess.Popen, *,
                  timeout_s: float = 10.0) -> None:
    try:
        if process.stdin is not None:
            process.stdin.close()
    except OSError:
        pass
    try:
        code = process.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired as exc:
        _kill_process_group(process)
        raise IndependentReviewerError(
            "worker did not exit after returning its report") from exc
    if code != 0:
        raise IndependentReviewerError(
            f"worker exited with code {code} after report: {_read_stderr(process)}")


def _run_independent_review(
    request: ReviewRequest,
    *,
    model_call: Callable[..., Any],
    model: str,
    max_tokens: int,
    max_turns: int,
    max_tool_calls: int,
    toolbox_kwargs: Mapping[str, Any] | None,
    timeout_s: float | None,
) -> Mapping:
    root = pathlib.Path(request.root)
    worker_script = pathlib.Path(__file__).resolve()
    with tempfile.TemporaryDirectory(prefix="t15-independent-review-") as tmp:
        snapshot = pathlib.Path(tmp) / "root"
        _snapshot(root, snapshot)
        payload = _request_payload(request, snapshot)
        payload.update({
            "max_tokens": int(max_tokens),
            "max_turns": int(max_turns),
            "max_tool_calls": int(max_tool_calls),
            "toolbox_kwargs": dict(toolbox_kwargs or {}),
        })
        process: subprocess.Popen | None = None
        timer: threading.Timer | None = None
        timed_out = threading.Event()
        try:
            process = subprocess.Popen(
                [sys.executable, "-B", str(worker_script), "--worker"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8",
                cwd=str(snapshot), env=_worker_env(), bufsize=1,
                start_new_session=(os.name == "posix"),
            )
            if timeout_s is not None and float(timeout_s) > 0:
                def watchdog() -> None:
                    timed_out.set()
                    if process is not None:
                        _kill_process_group(process)

                timer = threading.Timer(float(timeout_s), watchdog)
                timer.daemon = True
                timer.start()
            assert process.stdin is not None
            process.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
            process.stdin.flush()
            while True:
                assert process.stdout is not None
                line = process.stdout.readline()
                if timed_out.is_set():
                    raise IndependentReviewerError(
                        f"independent reviewer timed out after {timeout_s}s")
                if line == "":
                    try:
                        code = process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        code = None
                    raise IndependentReviewerError(
                        "worker exited without a report "
                        f"(code={code}): {_read_stderr(process)}")
                try:
                    message = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise IndependentReviewerError(
                        f"invalid worker protocol line: {exc.msg}") from exc
                if not isinstance(message, dict):
                    raise IndependentReviewerError(
                        "worker protocol message must be an object")
                kind = message.get("type")
                if kind == "model_call":
                    try:
                        result = model_call(
                            str(message.get("system") or ""),
                            str(message.get("user") or ""),
                            int(message.get("budget") or max_tokens),
                        )
                    except Exception as exc:
                        raise IndependentReviewerError(
                            "model proxy call failed: "
                            f"{type(exc).__name__}: {exc}") from exc
                    assert process.stdin is not None
                    process.stdin.write(json.dumps({
                        "type": "model_response",
                        "response": _response_payload(result),
                    }, ensure_ascii=False) + "\n")
                    process.stdin.flush()
                    continue
                if kind == "report":
                    raw = message.get("report")
                    if not isinstance(raw, dict):
                        raise IndependentReviewerError(
                            "worker report must be an object")
                    report = dict(raw)
                    if request.review_id:
                        report["review_id"] = request.review_id
                    report = validate_review_report(
                        report, gate_passed=request.gate.passed)
                    # The harness, not the model's self-report, attests these
                    # properties of the independent reviewer process.
                    reviewer = dict(report.get("reviewer") or {})
                    reviewer["model"] = model or str(reviewer.get("model", ""))
                    reviewer["session"] = f"independent-process:{process.pid}"
                    reviewer["readonly"] = True
                    report = dict(report)
                    report["reviewer"] = reviewer
                    _close_worker(process)
                    process = None
                    return report
                if kind == "error":
                    raise IndependentReviewerError(
                        str(message.get("error") or "worker error"))
                raise IndependentReviewerError(
                    f"unknown worker protocol message: {kind!r}")
        except IndependentReviewerError:
            raise
        except (OSError, ValueError, ReviewValidationError) as exc:
            raise IndependentReviewerError(
                f"independent reviewer failed: {type(exc).__name__}: {exc}") from exc
        finally:
            if timer is not None:
                timer.cancel()
            if process is not None:
                try:
                    if process.stdin is not None:
                        process.stdin.close()
                except OSError:
                    pass
                if process.poll() is None:
                    _kill_process_group(process)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                for stream in (process.stdout, process.stderr):
                    try:
                        if stream is not None:
                            stream.close()
                    except OSError:
                        pass


def make_independent_reviewer(
    call: Callable[..., dict] | None = None,
    model: str = "deepseek-flash",
    *,
    max_tokens: int = 2500,
    max_turns: int = 6,
    max_tool_calls: int = 12,
    toolbox_kwargs: Mapping[str, Any] | None = None,
    timeout_s: float | None = DEFAULT_REVIEW_TIMEOUT_S,
) -> Callable[[ReviewRequest], Mapping]:
    """Build a reviewer that runs the tool loop in a separate read-only process."""
    fn = call or default_model_call(model)

    def reviewer(request: ReviewRequest) -> Mapping:
        return _run_independent_review(
            request,
            model_call=fn,
            model=model,
            max_tokens=max_tokens,
            max_turns=max_turns,
            max_tool_calls=max_tool_calls,
            toolbox_kwargs=toolbox_kwargs,
            timeout_s=timeout_s,
        )

    return reviewer


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        raise SystemExit(_worker_main())
    raise SystemExit("independent_reviewer is an adapter; use make_independent_reviewer")
