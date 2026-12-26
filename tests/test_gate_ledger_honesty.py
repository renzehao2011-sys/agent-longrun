"""Retained old gates 8/9 (ERR-023): ledger tokens come from provider usage."""
from __future__ import annotations

from core import llm
from cost_ledger import CostLedger, tracked_call


def _online(monkeypatch):
    monkeypatch.setenv("PAP_OFFLINE", "0")
    monkeypatch.delenv("AGENT_LONGRUN_OFFLINE", raising=False)
    monkeypatch.setenv("PAP_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("PAP_API_KEY", "sk-test")
    monkeypatch.delenv("AGENT_LONGRUN_BASE_URL", raising=False)
    monkeypatch.delenv("AGENT_LONGRUN_API_KEY", raising=False)


def test_provider_usage_is_recorded_not_model_claim(monkeypatch, tmp_path):
    _online(monkeypatch)
    monkeypatch.setattr(
        llm, "_request_json",
        lambda url, headers, payload, timeout: {
            "choices": [{
                "message": {
                    "content": (
                        "=== META ===\ns: ok\n"
                        "tokens_used: 999 / 999\n"
                        "=== DELTA ===\n=== NOTE ===\n"
                    ),
                },
            }],
            "usage": {
                "prompt_tokens": 11,
                "completion_tokens": 7,
                "prompt_cache_hit_tokens": 3,
                "prompt_cache_miss_tokens": 7,
            },
        },
    )
    ledger = CostLedger(tmp_path)
    call = tracked_call(
        lambda system, user, budget: llm.call(
            "stub-model", system, user, budget,
        ),
        ledger, "executor", "stub-model",
    )
    result = call("system", "user", 100)
    assert "999 / 999" in result["text"]   # model self-report exists...
    entry = ledger.entries()[0]            # ...but it is not what we record
    assert entry["tokens_in"] == 11
    assert entry["tokens_out"] == 7
    assert entry["component"] == "executor"
    assert entry["ok"] is True


def test_missing_usage_records_zero_not_a_guess(monkeypatch, tmp_path):
    _online(monkeypatch)
    monkeypatch.setattr(
        llm, "_request_json",
        lambda url, headers, payload, timeout: {
            "choices": [{"message": {"content": "hello"}}],
        },
    )
    ledger = CostLedger(tmp_path)
    call = tracked_call(
        lambda system, user, budget: llm.call(
            "stub-model", system, user, budget,
        ),
        ledger, "executor", "stub-model",
    )
    result = call("system", "user", 100)
    assert result["tokens_in"] == 0 and result["tokens_out"] == 0
    entry = ledger.entries()[0]
    assert entry["tokens_in"] == 0 and entry["tokens_out"] == 0
