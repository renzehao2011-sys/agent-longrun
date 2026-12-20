"""Checkpoint-review Q-FP corpus and metric harness."""
from __future__ import annotations

from review_qfp import (
    JudgeResult,
    build_cases,
    evaluate,
    failures,
    make_model_judge,
    metrics,
    validate_cases,
)


def _perfect(case):
    return JudgeResult(case.expected_findings,
                       sorted(case.expected_verdicts)[0])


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
