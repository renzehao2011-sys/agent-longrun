"""Checkpoint-review Q-FP corpus and metric harness."""
from __future__ import annotations

import json

import pytest

from cost_ledger import CostLedger
from review_qfp import (
    JudgeResult,
    build_cases,
    build_tool_cases,
    evaluate,
    failures,
    make_model_judge,
    make_qfp_reviewer,
    metrics,
    validate_cases,
)


REPORT = {
    "protocol": "checkpoint-review-v1",
    "review_id": "R1",
    "reviewer": {"model": "stub", "session": "qfp", "readonly": True},
    "node": {"id": "M1", "kind": "key_node", "plan_revision": 1},
    "gate": {"status": "pass", "evidence_refs": ["gate:1"]},
    "artifacts": [{"path": "src/calc.py", "content_hash": "sha256:x"}],
    "findings": [],
    "preserve": [],
    "assumption_check": [],
    "not_reviewed": [],
    "unverified": [],
    "human_required": False,
    "verdict": "PROCEED",
    "summary": "ok",
}


def _perfect(case):
    return JudgeResult(case.expected_findings,
                       sorted(case.expected_verdicts)[0],
                       frozenset(case.expected_severities))


def test_checkpoint_qfp_perfect_judge_has_no_failures():
    cases = build_cases()
    assert validate_cases(cases) == []
    trials = evaluate(_perfect, cases, repeats=3)
    assert failures(trials) == []
    for name, (num, den) in metrics(trials).items():
        if name.startswith("假阳性"):
            assert num == 0, (name, num, den)
        else:
            assert num == den, (name, num, den)


def test_checkpoint_qfp_counts_false_positive_on_clean_case():
    cases = build_cases()

    def judge(case):
        if case.id == "qfp_clean":
            return JudgeResult(frozenset({"correctness"}), "ASK_ME")
        return _perfect(case)

    trials = evaluate(judge, cases, repeats=1)
    values = metrics(trials)
    assert values["假阳性 (正常/假症状组被报)"][0] == 1
    assert failures(trials)


def test_checkpoint_qfp_catches_missing_finding():
    cases = build_cases()
    target = next(case for case in cases if case.expected_findings)
    missing = next(iter(target.expected_findings))

    def judge(case):
        if case.id != target.id:
            return _perfect(case)
        perfect = _perfect(case)
        return JudgeResult(perfect.findings - {missing}, perfect.action,
                           perfect.severities)

    trials = evaluate(judge, cases, repeats=1)
    bad = failures(trials)
    assert any(target.id in item and "findings" in item for item in bad)
    assert metrics(trials)["检出 (有缺陷的 case 全部命中)"][0] < len(
        [case for case in cases if case.expected_findings]
    )


def test_checkpoint_qfp_catches_wrong_location():
    cases = build_cases()
    target = next(case for case in cases if case.expected_findings)
    wrong = next(
        category for category in (
            "correctness", "requirement", "scope", "test-evidence",
            "claim", "security", "assumption",
        )
        if category not in target.expected_findings
    )

    def judge(case):
        if case.id != target.id:
            return _perfect(case)
        return JudgeResult(frozenset({wrong}),
                           sorted(case.expected_verdicts)[0], frozenset())

    trials = evaluate(judge, cases, repeats=1)
    assert any(target.id in item for item in failures(trials))


def test_checkpoint_qfp_repeats_expand_denominators():
    cases = build_cases()
    clean = [
        case for case in cases
        if case.group in ("clean", "false_symptom")
        and not case.expected_findings
        and "PROCEED" in case.expected_verdicts
    ]
    target = clean[0]
    calls = {}

    def flaky(case):
        calls[case.id] = calls.get(case.id, 0) + 1
        if case.id == target.id and calls[case.id] == 2:
            return JudgeResult(frozenset({"correctness"}), "ASK_ME")
        return _perfect(case)

    trials = evaluate(flaky, cases, repeats=3)
    assert len(trials) == len(cases) * 3
    num, den = metrics(trials)["假阳性 (正常/假症状组被报)"]
    assert num == 1
    assert den == len(clean) * 3
    assert any(target.id in item for item in failures(trials))


def test_qfp_scores_severity_only_on_archived_labels():
    cases = {case.id: case for case in build_cases()}
    assert cases["real_b_pricing"].expected_severities == (
        ("correctness", "minor"),)
    assert cases["real_c_mod3_before_test"].expected_severities == (
        ("test-evidence", "minor"),)
    assert cases["real_b_t1_report"].expected_severities == ()

    def wrong_severity(case):
        severities = frozenset(case.expected_severities)
        if case.id == "real_b_pricing":
            severities = frozenset({("correctness", "blocker")})
        return JudgeResult(case.expected_findings,
                           sorted(case.expected_verdicts)[0], severities)

    trials = evaluate(wrong_severity, build_cases(), repeats=1)
    bad = failures(trials)
    assert any("real_b_pricing" in item and "severity" in item
               for item in bad)
    values = metrics(trials)
    name = "严重度匹配 (已标注 category)"
    assert values[name][1] == 6
    assert values[name][0] == 5


def test_real_holdout_includes_test_evidence_and_c_before_after_split():
    cases = {case.id: case for case in build_cases()}
    for case_id in (
        "real_a4_task_queue",
        "real_b_pricing",
        "real_c_mod3_before_test",
        "real_c_mod3_after_test",
    ):
        assert cases[case_id].evidence, case_id
        assert cases[case_id].evidence[0][0].startswith("tests/")
        assert cases[case_id].gate_stdout != ""

    before = cases["real_c_mod3_before_test"]
    after = cases["real_c_mod3_after_test"]
    assert before.expected_findings == frozenset({"test-evidence"})
    assert after.expected_findings == frozenset()
    assert before.evidence != after.evidence
    assert "safe_div(6, 2)" not in before.evidence[0][1]
    assert "safe_div(6, 2)" in after.evidence[0][1]


def test_real_holdout_includes_agent_pap_r2_and_expansion_21_case_corpus():
    cases = build_cases()
    by_id = {case.id: case for case in cases}
    assert len(cases) == 21
    # R2 T2 is excluded as ambiguous (2026-12-31); its candidate evidence
    # remains under acceptance/t20-r2-candidates/.
    assert "real_agent_pap_r2_t2_tool_prune" not in by_id
    t1 = by_id["real_agent_pap_r2_t1_select_tools"]
    assert t1.expected_findings == frozenset({"correctness", "test-evidence"})
    assert t1.expected_severities == (
        ("correctness", "minor"), ("test-evidence", "minor"))
    assert t1.expected_verdicts == frozenset({"PROCEED"})
    assert t1.gate_stdout == "10 passed"
    assert t1.evidence
    for case_id in (
        "real_core_llm_long_run_robustness",
        "real_protocol_fenced_header_parser",
    ):
        case = by_id[case_id]
        assert case.expected_findings == frozenset({"correctness"})
        assert case.expected_severities == (("correctness", "blocker"),)
        assert case.expected_verdicts == frozenset(
            {"BLOCK", "ASK_ME", "REVERT", "NARROW"})


def test_real_holdout_expanded_to_thirteen_cases():
    real = [
        case for case in build_cases()
        if case.split == "holdout" and case.id.startswith("real_")
    ]
    assert len(real) == 13
    assert {
        case.id for case in real if case.expected_findings
    } == {
        "real_b_pricing", "real_c_mod3_before_test",
        "real_agent_pap_r2_t1_select_tools",
        "real_core_llm_long_run_robustness",
        "real_protocol_fenced_header_parser",
    }
    for case in real:
        assert case.evidence and case.gate_stdout
        if case.id in {
            "real_core_llm_long_run_robustness",
            "real_protocol_fenced_header_parser",
        }:
            assert "PROCEED" not in case.expected_verdicts
        else:
            assert case.expected_verdicts == frozenset({"PROCEED"})


def test_tool_suite_has_cross_file_and_large_file_cases():
    cases = build_tool_cases()
    assert validate_cases(cases) == []
    by_id = {case.id: case for case in cases}
    cross = by_id["tool_cross_file_scale"]
    assert cross.context_files == (("src/config.py", "FACTOR = 3\n"),)
    assert "FACTOR" in cross.task_context
    assert "return x * FACTOR" in cross.files[0][1]
    assert "x * 2" in cross.task_context
    assert cross.changed_paths == ("src/calc.py",)

    large = by_id["tool_large_file_bottom"]
    source = large.files[0][1]
    assert len(source) > 12000
    assert source.index("def target(a, b):") > 12000
    assert "return a + b" in source
    assert not large.evidence and not large.context_files


def test_main_qfp_cases_do_not_trigger_tool_evidence():
    from tool_reviewer_adapter import needs_tool_evidence

    def reviewer(request):
        assert needs_tool_evidence(request) is False, request.node_id
        return {"findings": [], "verdict": "PROCEED"}

    judged = make_model_judge(reviewer)
    for case in build_cases():
        judged(case)


def test_qfp_model_judge_passes_evidence_paths_to_reviewer():
    case = next(
        item for item in build_cases()
        if item.id == "real_c_mod3_before_test")
    seen = {}

    def reviewer(request):
        seen["evidence_paths"] = request.evidence_paths
        seen["test_text"] = (
            request.root / request.evidence_paths[0]).read_text(encoding="utf-8")
        return {
            "findings": [{"category": "test-evidence"}],
            "verdict": "PROCEED",
        }

    result = make_model_judge(reviewer)(case)
    assert seen["evidence_paths"] == ("tests/test_mod_3.py",)
    assert "safe_div(6, 3)" in seen["test_text"]
    assert result.findings == frozenset({"test-evidence"})


def test_qfp_reviewer_records_calls_in_cost_ledger(tmp_path):
    case = next(item for item in build_cases() if item.id == "qfp_clean")
    ledger = CostLedger(
        tmp_path, filename="qfp-cost.jsonl", run_id="qfp-test")

    def call(system, user, budget):
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "tokens_in": 120, "tokens_out": 34, "hit_rate": 0.5,
        }

    reviewer = make_qfp_reviewer(call=call, ledger=ledger)
    result = make_model_judge(reviewer)(case)
    assert result.findings == frozenset() and result.action == "PROCEED"
    entries = ledger.entries()
    assert len(entries) == 1
    entry = entries[0]
    assert entry["component"] == "qfp_reviewer"
    assert entry["phase"] == "qfp"
    assert entry["run_id"] == "qfp-test"
    assert entry["tokens_in"] == 120 and entry["tokens_out"] == 34
    assert entry["ok"] is True and entry["error"] == ""
    assert ledger.summary()["total"]["calls"] == 1


def test_qfp_reviewer_records_failed_model_call(tmp_path):
    case = next(item for item in build_cases() if item.id == "qfp_clean")
    ledger = CostLedger(
        tmp_path, filename="qfp-cost.jsonl", run_id="qfp-error")

    def call(system, user, budget):
        raise RuntimeError("boom")

    reviewer = make_qfp_reviewer(call=call, ledger=ledger)
    with pytest.raises(RuntimeError, match="boom"):
        make_model_judge(reviewer)(case)
    entry = ledger.entries()[0]
    assert entry["ok"] is False and entry["error"] == "RuntimeError"
    assert ledger.summary()["total"]["errors"] == 1


def test_qfp_reviewer_can_use_tool_mode(tmp_path):
    case = next(item for item in build_cases() if item.id == "qfp_clean")
    ledger = CostLedger(
        tmp_path, filename="qfp-cost.jsonl", run_id="qfp-tool")
    turns = {"n": 0}

    def call(system, user, budget):
        turns["n"] += 1
        if turns["n"] == 1:
            return {
                "text": '<tool_call>{"name":"read_file","arguments":'
                        '{"path":"src/calc.py"}}</tool_call>',
                "tokens_in": 20, "tokens_out": 8,
            }
        return {"text": json.dumps(REPORT, ensure_ascii=False),
                "tokens_in": 21, "tokens_out": 9}

    reviewer = make_qfp_reviewer(
        call=call, ledger=ledger, reviewer="tool")
    result = make_model_judge(reviewer)(case)
    assert result.findings == frozenset() and result.action == "PROCEED"
    assert turns["n"] == 2
    assert len(ledger.entries()) == 2


def test_qfp_reviewer_can_use_independent_mode(tmp_path):
    case = next(item for item in build_cases() if item.id == "qfp_clean")
    ledger = CostLedger(
        tmp_path, filename="qfp-cost.jsonl", run_id="qfp-independent")
    calls = {"n": 0}

    def call(system, user, budget):
        calls["n"] += 1
        return {
            "text": json.dumps(REPORT, ensure_ascii=False),
            "tokens_in": 30, "tokens_out": 12,
        }

    reviewer = make_qfp_reviewer(
        call=call, ledger=ledger, reviewer="independent")
    result = make_model_judge(reviewer)(case)
    assert result.findings == frozenset() and result.action == "PROCEED"
    assert calls["n"] == 1
    entries = ledger.entries()
    assert len(entries) == 1
    assert entries[0]["component"] == "qfp_reviewer"
    assert entries[0]["phase"] == "qfp"
