"""Own LLM wrapper: config, retries, secrets and provider usage."""
from __future__ import annotations

import http.client

import pytest

from core import llm
from core.protocol import parse_response


def _online(monkeypatch):
    monkeypatch.setenv("PAP_OFFLINE", "0")
    monkeypatch.delenv("AGENT_LONGRUN_OFFLINE", raising=False)
    monkeypatch.setenv("PAP_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("PAP_API_KEY", "sk-test")
    monkeypatch.delenv("AGENT_LONGRUN_BASE_URL", raising=False)
    monkeypatch.delenv("AGENT_LONGRUN_API_KEY", raising=False)


def test_offline_stub_is_valid_own_protocol(monkeypatch):
    monkeypatch.setenv("PAP_OFFLINE", "1")
    monkeypatch.delenv("AGENT_LONGRUN_OFFLINE", raising=False)
    result = llm.call("deepseek-flash", "system", "user", 100)
    assert result["cached"] is True
    assert result["tokens_in"] > 0 and result["tokens_out"] > 0
    parsed = parse_response(result["text"])
    assert parsed.status == "need"


def test_payload_and_provider_usage_are_used(monkeypatch):
    _online(monkeypatch)
    captured = {}

    def fake_request(url, headers, payload, timeout):
        captured.update(url=url, headers=headers, payload=payload, timeout=timeout)
        return {
            "choices": [{"message": {"content": "hello"}}],
            "usage": {
                "prompt_tokens": 123,
                "completion_tokens": 45,
                "prompt_cache_hit_tokens": 30,
                "prompt_cache_miss_tokens": 70,
            },
        }

    monkeypatch.setattr(llm, "_request_json", fake_request)
    result = llm.call(
        "stub-model", b"system-bytes", "user-text", 321,
        response_format={"type": "json_object"},
    )
    assert captured["url"] == "https://example.invalid/v1/chat/completions"
    assert captured["payload"]["model"] == "stub-model"
    assert captured["payload"]["max_tokens"] == 321
    assert captured["payload"]["messages"][0]["content"] == "system-bytes"
    assert captured["payload"]["response_format"] == {"type": "json_object"}
    assert result == {
        "text": "hello",
        "tokens_in": 123,
        "tokens_out": 45,
        "hit_rate": 0.3,
        "cached": False,
        "finish_reason": "",
        "reasoning_tokens": 0,
    }


def test_provider_reports_truncation_and_reasoning_tokens(monkeypatch):
    _online(monkeypatch)

    def fake_request(url, headers, payload, timeout):
        return {
            "choices": [{
                "message": {"content": "partial"},
                "finish_reason": "length",
            }],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 8000,
                "completion_tokens_details": {"reasoning_tokens": 7950},
            },
        }

    monkeypatch.setattr(llm, "_request_json", fake_request)
    result = llm.call("stub-model", "system", "user", 8000)
    assert result["finish_reason"] == "length"
    assert result["reasoning_tokens"] == 7950
    assert result["tokens_out"] == 8000


def test_reasoning_floor_is_configurable(monkeypatch):
    assert llm.effective_budget("deepseek-flash", 1200) == 5000
    monkeypatch.setenv("AGENT_LONGRUN_OUTPUT_BUDGET_MIN", "100")
    assert llm.effective_budget("deepseek-flash", 1200) == 1200


def test_transport_error_is_retried(monkeypatch):
    _online(monkeypatch)
    monkeypatch.setenv("AGENT_LONGRUN_LLM_ATTEMPTS", "3")
    calls = []

    def flaky(url, headers, payload, timeout):
        calls.append(1)
        if len(calls) == 1:
            raise llm.LLMTransportError("boom", kind="transport", retryable=True)
        return {
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 2},
        }

    monkeypatch.setattr(llm, "_request_json", flaky)
    monkeypatch.setattr(llm.time, "sleep", lambda _seconds: None)
    result = llm.call("stub-model", "system", "user", 10)
    assert result["text"] == "ok"
    assert len(calls) == 2


def test_chunked_read_http_exception_is_retryable_transport(monkeypatch):
    def broken_urlopen(*args, **kwargs):
        raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(llm.urllib.request, "urlopen", broken_urlopen)
    with pytest.raises(llm.LLMTransportError) as exc:
        llm._request_json("https://example.invalid/v1", {}, {}, 10)
    assert exc.value.retryable is True


def test_http_401_is_not_retried(monkeypatch):
    _online(monkeypatch)
    monkeypatch.setenv("AGENT_LONGRUN_LLM_ATTEMPTS", "3")
    calls = []

    def unauthorized(url, headers, payload, timeout):
        calls.append(1)
        raise llm._HTTPFailure(401, "bad key")

    monkeypatch.setattr(llm, "_request_json", unauthorized)
    monkeypatch.setattr(llm.time, "sleep", lambda _seconds: None)
    with pytest.raises(llm.LLMTransportError) as exc:
        llm.call("stub-model", "system", "user", 10)
    assert exc.value.status == 401
    assert len(calls) == 1


def test_missing_config_raises_config_error(monkeypatch):
    monkeypatch.setenv("PAP_OFFLINE", "0")
    monkeypatch.delenv("AGENT_LONGRUN_OFFLINE", raising=False)
    monkeypatch.delenv("PAP_BASE_URL", raising=False)
    monkeypatch.delenv("PAP_API_KEY", raising=False)
    monkeypatch.delenv("AGENT_LONGRUN_BASE_URL", raising=False)
    monkeypatch.delenv("AGENT_LONGRUN_API_KEY", raising=False)
    with pytest.raises(llm.LLMConfigError):
        llm.call("stub-model", "system", "user", 10)


def test_secret_in_prompt_is_rejected_before_request(monkeypatch):
    _online(monkeypatch)
    called = []
    monkeypatch.setattr(
        llm, "_request_json",
        lambda *args, **kwargs: called.append(1) or {},
    )
    with pytest.raises(llm.LLMConfigError):
        llm.call("stub-model", "system", "user sk-" + "a" * 24, 10)
    assert not called


def test_secret_guard_ignores_ordinary_words_and_code_mentions(monkeypatch):
    # Real prompts contain identifiers like task-input / risk-free and source
    # text discussing the guard itself; only token-shaped secrets are rejected.
    monkeypatch.delenv("AGENT_LONGRUN_API_KEY", raising=False)
    monkeypatch.delenv("PAP_API_KEY", raising=False)
    llm.assert_no_secret_in("task-input and risk-free selection")
    llm.assert_no_secret_in('SECRET_PREFIX = ("sk-", "Bearer ")')
    llm.assert_no_secret_in("test fixture: user sk-secret / Bearer abcdefgh12345678")
    with pytest.raises(llm.LLMConfigError):
        llm.assert_no_secret_in("Authorization: Bearer " + "a" * 32)
    with pytest.raises(llm.LLMConfigError):
        llm.assert_no_secret_in("token sk-" + "a" * 24)
    monkeypatch.setenv("PAP_API_KEY", "sk-short")
    with pytest.raises(llm.LLMConfigError):
        llm.assert_no_secret_in("value sk-short")
