"""Checkpoint-review Q-FP corpus and metric harness."""
from __future__ import annotations

from review_qfp import (
    JudgeResult,
    build_cases,
    evaluate,
    failures,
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
