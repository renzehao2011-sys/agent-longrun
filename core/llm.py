"""Own thin OpenAI-compatible LLM client.

The wrapper owns configuration, retry/error classification and usage parsing;
it never imports the vendor ``pap.llm`` module.  The returned dict keeps the
shape already consumed by ``cost_ledger.tracked_call`` and the adapters.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from core.protocol import build_response

SECRET_PREFIX = ("sk-", "Bearer ")
_SECRET_PATTERNS = (
    # Real keys start with sk- at a token boundary; ordinary words such as
    # "task-input" and short test fixtures must not trip the guard (real
    # repo prompts contain them constantly).
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{24,}"),
)
DEFAULT_MAX_TOKENS = 8000
DEFAULT_ATTEMPTS = 3
DEFAULT_TIMEOUT = 120

# Provisional compatibility floors copied from the current production model
# profiles, not a claim of T24 calibration.  Override with
# AGENT_LONGRUN_OUTPUT_BUDGET_MIN (or PAP_OUTPUT_BUDGET_MIN).
MODEL_OUTPUT_FLOORS = {
    "deepseek-flash": 5000,
    "deepseek-v4-pro": 8000,
}


class LLMError(RuntimeError):
    """Base error with a stable kind and optional HTTP status."""

    def __init__(
        self,
        message: str,
        *,
        kind: str = "llm_error",
        status: int | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.kind = kind
        self.status = status
        self.retryable = retryable


class LLMConfigError(LLMError):
    def __init__(self, message: str) -> None:
        super().__init__(message, kind="config", retryable=False)


class LLMTransportError(LLMError):
    pass


class LLMResponseError(LLMError):
    def __init__(self, message: str) -> None:
        super().__init__(message, kind="response", retryable=False)


class _HTTPFailure(Exception):
    def __init__(self, status: int, detail: str = "") -> None:
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


def _env(*names: str, default: str | None = None) -> str | None:
    for name in names:
        value = os.environ.get(name)
        if value is not None and value.strip() != "":
            return value.strip()
    return default


def offline() -> bool:
    for name in ("AGENT_LONGRUN_OFFLINE", "PAP_OFFLINE"):
        if name in os.environ:
            return os.environ[name].strip() != "0"
    return True


def _env_file_hint() -> str:
    return _env("AGENT_LONGRUN_ENV_FILE", "PAP_ENV_FILE") or "/root/.config/pap/.env"


def effective_budget(model: str, max_tokens: int | None = None) -> int:
    if max_tokens is not None:
        want = int(max_tokens)
    else:
        raw = _env("AGENT_LONGRUN_MAX_TOKENS", "PAP_MAX_TOKENS")
        want = int(raw) if raw else DEFAULT_MAX_TOKENS
    raw_floor = _env("AGENT_LONGRUN_OUTPUT_BUDGET_MIN", "PAP_OUTPUT_BUDGET_MIN")
    floor = int(raw_floor) if raw_floor is not None else MODEL_OUTPUT_FLOORS.get(model, 0)
    return max(want, floor)


def assert_no_secret_in(text: str) -> None:
    configured = _env("AGENT_LONGRUN_API_KEY", "PAP_API_KEY") or ""
    if configured and configured in text:
        raise LLMConfigError("明文密钥出现在将要发送的内容里（当前配置 key）")
    for pattern in _SECRET_PATTERNS:
        match = pattern.search(text)
        if match:
            raise LLMConfigError(
                f"明文密钥出现在将要发送的内容里（{match.group(0)[:3]}…）"
            )


def _request_json(
    url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int
) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:500]
        except Exception:
            pass
        raise _HTTPFailure(int(exc.code), detail) from exc
    except (
        urllib.error.URLError, TimeoutError, OSError,
        http.client.HTTPException,
    ) as exc:
        raise LLMTransportError(
            f"transport error: {type(exc).__name__}: {exc}", kind="transport",
            retryable=True,
        ) from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMResponseError("provider response is not valid JSON") from exc
    if not isinstance(data, dict):
        raise LLMResponseError("provider response must be a JSON object")
    return data


def _stub_response(budget: int) -> str:
    return build_response(
        status="need",
        actions=(),
        note="offline stub: configure API or inject call",
    )


def call(
    model: str,
    system: bytes | str,
    user: str,
    max_tokens: int | None = None,
    *,
    stub_text: str | None = None,
    response_format: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call a chat-completions endpoint; return text and provider usage."""
    system_text = (
        system.decode("utf-8", "replace") if isinstance(system, (bytes, bytearray))
        else str(system)
    )
    user_text = str(user)
    budget = effective_budget(model, max_tokens)

    if offline():
        text = stub_text if stub_text is not None else _stub_response(budget)
        return {
            "text": text,
            "tokens_in": max(1, len(system_text) // 4 + len(user_text) // 4),
            "tokens_out": max(1, min(budget, len(text) // 4)),
            "hit_rate": 0.0,
            "cached": True,
            "finish_reason": "stop",
            "reasoning_tokens": 0,
        }

    base = _env("AGENT_LONGRUN_BASE_URL", "PAP_BASE_URL")
    key = _env("AGENT_LONGRUN_API_KEY", "PAP_API_KEY")
    if not base or not key:
        raise LLMConfigError(
            "缺少 AGENT_LONGRUN_BASE_URL/PAP_BASE_URL 或 "
            "AGENT_LONGRUN_API_KEY/PAP_API_KEY"
            f"（env 文件默认 {_env_file_hint()}）"
        )
    assert_no_secret_in(system_text)
    assert_no_secret_in(user_text)

    temperature = float(_env("AGENT_LONGRUN_TEMPERATURE", "PAP_TEMPERATURE") or "0")
    payload: dict[str, Any] = {
        "model": _env("AGENT_LONGRUN_MODEL_ID", "PAP_MODEL_ID") or model,
        "messages": [
            {"role": "system", "content": system_text},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": budget,
        "temperature": temperature,
    }
    retention = _env("AGENT_LONGRUN_CACHE_RETENTION", "PAP_CACHE_RETENTION")
    if retention:
        payload["prompt_cache_retention"] = retention
    if response_format is not None:
        payload["response_format"] = response_format

    attempts = max(1, int(_env("AGENT_LONGRUN_LLM_ATTEMPTS", "PAP_LLM_ATTEMPTS") or DEFAULT_ATTEMPTS))
    timeout = int(_env("AGENT_LONGRUN_LLM_TIMEOUT", "PAP_LLM_TIMEOUT") or DEFAULT_TIMEOUT)
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    }
    url = base.rstrip("/") + "/chat/completions"
    last: LLMError | None = None
    data: dict[str, Any] | None = None
    for attempt in range(attempts):
        try:
            data = _request_json(url, headers, payload, timeout)
            break
        except _HTTPFailure as exc:
            retryable = exc.status in (408, 409, 425, 429) or exc.status >= 500
            last = LLMTransportError(
                f"HTTP {exc.status}: {exc.detail[:200]}",
                kind="http_status", status=exc.status, retryable=retryable,
            )
            if not retryable or attempt == attempts - 1:
                raise last from exc
        except LLMError as exc:
            last = exc
            if not exc.retryable or attempt == attempts - 1:
                raise
        if attempt < attempts - 1:
            time.sleep(min(2 + 3 * attempt, 10))
    if data is None:
        raise last or LLMTransportError("LLM call failed without a response")

    try:
        choices = data["choices"]
        choice = choices[0]
        text = choice["message"]["content"]
        if not isinstance(text, str):
            raise TypeError("content must be a string")
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMResponseError("provider response is missing choices[0].message.content") from exc

    usage = data.get("usage") or {}
    tokens_in = int(usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0)
    tokens_out = int(usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0)
    output_details = usage.get("completion_tokens_details")
    reasoning_tokens = 0
    if isinstance(output_details, dict):
        reasoning_tokens = int(output_details.get("reasoning_tokens", 0) or 0)
    cache = int(usage.get("prompt_cache_hit_tokens", 0) or 0)
    if not cache and isinstance(usage.get("prompt_tokens_details"), dict):
        cache = int(usage["prompt_tokens_details"].get("cached_tokens", 0) or 0)
    miss = int(usage.get("prompt_cache_miss_tokens", 0) or 1)
    hit_rate = round(cache / (cache + miss), 3) if (cache + miss) else 0.0
    return {
        "text": text,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "hit_rate": hit_rate,
        "cached": False,
        "finish_reason": str(choice.get("finish_reason") or ""),
        "reasoning_tokens": reasoning_tokens,
    }
