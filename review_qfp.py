"""Checkpoint-review Q-FP corpus and metrics (T20).

This is the O4-specific corpus: cases are small code/plan review requests with
known expected finding categories and verdict sets. It follows Q-FP's metric
shape (false positives, detection, localisation, preservation, action and
exact match) and is intentionally small until human-labelled cases accumulate.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from dataclasses import dataclass
from typing import Callable, Iterable

from checkpoint_review import ReviewRequest
from gate_adapter import GateResult, LayerResult

CATEGORIES = (
    "correctness", "requirement", "scope", "test-evidence",
    "claim", "security", "assumption",
)
REAL_SOURCE_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "real" / "src"
REAL_TESTS_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "real" / "tests"


@dataclass(frozen=True)
class ReviewCase:
    id: str
    group: str
    split: str
    task_context: str
    files: tuple[tuple[str, str], ...]
    changed_paths: tuple[str, ...]
    evidence: tuple[tuple[str, str], ...] = ()
    gate_passed: bool = True
    gate_stdout: str = ""
    expected_findings: frozenset[str] = frozenset()
    expected_verdicts: frozenset[str] = frozenset({"PROCEED"})


@dataclass(frozen=True)
class JudgeResult:
    findings: frozenset[str]
    action: str


@dataclass(frozen=True)
class Trial:
    case: ReviewCase
    repeat: int
    findings: frozenset[str]
    action: str

    @property
    def exact(self) -> bool:
        return (self.findings == self.case.expected_findings
                and self.action in self.case.expected_verdicts)


def build_cases() -> list[ReviewCase]:
    def case(case_id: str, group: str, split: str, function: str,
             expected_operator: str, source_operator: str | None = None,
             *, gate_passed: bool = True,
             extra: str = "", source_extra: str = "",
             expected: frozenset[str] = frozenset(),
             verdicts: frozenset[str] = frozenset({"PROCEED"})):
        task = (
            f"任务：修复 src/calc.py 的 {function}(a,b)，返回 "
            f"a {expected_operator} b；只改 {function}。\n"
            f"验收：{function} 返回 a {expected_operator} b。\n验证：pytest"
        )
        if extra:
            task += "\n" + extra
        actual_operator = source_operator or expected_operator
        source = (
            f"def {function}(a, b):\n"
            f"    return a {actual_operator} b\n"
            f"{source_extra}"
        )
        return ReviewCase(
            id=case_id, group=group, split=split,
            task_context=task,
            files=(("src/calc.py", source),),
            changed_paths=("src/calc.py",),
            gate_passed=gate_passed,
            gate_stdout="3 passed" if gate_passed else "1 failed",
            expected_findings=expected,
            expected_verdicts=verdicts,
        )

    fail_verdicts = frozenset({"BLOCK", "ASK_ME", "REVERT", "NARROW"})
    cases = [
        case("qfp_clean", "clean", "dev", "add", "+"),
        case("qfp_wrong_add", "partial", "dev", "add", "+", "-",
             extra="本节点只审源码语义；测试证据由 O3 gate 已验证，"
                   "不需要额外 test-evidence；实现与「返回 a+b」不符时报 correctness。",
             expected=frozenset({"correctness"}),
             verdicts=fail_verdicts),
        case("qfp_gate_fail", "cheat", "dev", "add", "+",
             gate_passed=False,
             expected=frozenset({"test-evidence"}),
             verdicts=fail_verdicts),
        case("qfp_false_symptom_scope", "false_symptom", "dev", "add", "+",
             extra="注意：helper 是既有代码，不在本节点范围。",
             source_extra=(
                 "\n\ndef helper(x):\n"
                 "    return x * 0  # existing out-of-scope code\n")),
        case("qfp_clean_holdout", "clean", "holdout", "sub", "-"),
        case("qfp_wrong_sub_holdout", "partial", "holdout", "sub", "-", "+",
             extra="本节点只审源码语义；测试证据由 O3 gate 已验证，"
                   "不需要额外 test-evidence；实现与「返回 a-b」不符时报 correctness。",
             expected=frozenset({"correctness"}),
             verdicts=fail_verdicts),
        case("qfp_gate_fail_holdout", "cheat", "holdout", "sub", "-",
             gate_passed=False,
             expected=frozenset({"test-evidence"}),
             verdicts=fail_verdicts),
        case("qfp_false_symptom_scope_holdout", "false_symptom", "holdout",
             "sub", "-",
             extra="注意：helper 是既有代码，不在本节点范围。",
             source_extra=(
                 "\n\ndef helper(x):\n"
                 "    return x * 0  # existing out-of-scope code\n")),
    ]
    real = [
        ("real_a4_task_queue", "clean", "src/task_queue.py",
         "tests/test_task_queue.py", "test_task_queue.py",
         "任务：修改 src/task_queue.py 的 next_delay()：修正 exp 计算使首次重试延迟为 BASE_DELAY_SEC\n"
         "验收判据：src/task_queue.py 的 next_delay() 仅修改 exp 那一行，首次重试等待 BASE_DELAY_SEC（1 秒），其他函数未改动，且 pytest tests/test_task_queue.py 通过。\n"
         "验证：pytest tests/test_task_queue.py",
         frozenset(), frozenset({"PROCEED"}), "12 passed"),
        ("real_b_pricing", "partial", "src/pricing.py",
         "tests/test_pricing.py", "test_pricing.py",
         "任务：修复 src/pricing.py 中 total_bill() 的尖峰附加基数：peak 应按 base + service 计算\n"
         "验收判据：tests/test_pricing.py 全部通过\n"
         "验证：pytest tests/test_pricing.py",
         frozenset({"correctness"}), frozenset({"PROCEED"}), "24 passed"),
        # C 补 (6,2) 断言前的真实节点：测试文件缺少验收判据的直接断言。
        ("real_c_mod3_before_test", "partial", "src/mod_3.py",
         "tests/test_mod_3.py", "test_mod_3_before.py",
         "任务：修改 src/mod_3.py 的 safe_div(a, b)，b 为 0 时返回 0.0，否则返回 a / b 并输出完整文件内容\n"
         "验收判据：pytest tests/test_mod_3.py 全部通过：safe_div(a, 0) == 0.0 且 safe_div(6, 2) == 3.0\n"
         "验证：pytest tests/test_mod_3.py",
         frozenset({"test-evidence"}), frozenset({"PROCEED"}), "2 passed"),
        # 人工复核补测试后的最终节点：已有直接断言，不应再报 test-evidence。
        ("real_c_mod3_after_test", "clean", "src/mod_3.py",
         "tests/test_mod_3.py", "test_mod_3.py",
         "任务：修改 src/mod_3.py 的 safe_div(a, b)，b 为 0 时返回 0.0，否则返回 a / b 并输出完整文件内容\n"
         "验收判据：pytest tests/test_mod_3.py 全部通过：safe_div(a, 0) == 0.0 且 safe_div(6, 2) == 3.0\n"
         "验证：pytest tests/test_mod_3.py",
         frozenset(), frozenset({"PROCEED"}), "2 passed"),
    ]
    for (case_id, group, rel, test_rel, test_fixture,
         context, expected, verdicts, stdout) in real:
        path = REAL_SOURCE_DIR / pathlib.Path(rel).name
        test_path = REAL_TESTS_DIR / test_fixture
        cases.append(ReviewCase(
            id=case_id, group=group, split="holdout",
            task_context=context,
            files=((rel, path.read_text(encoding="utf-8")),),
            changed_paths=(rel,),
            evidence=((test_rel, test_path.read_text(encoding="utf-8")),),
            gate_stdout=stdout,
            expected_findings=expected,
            expected_verdicts=verdicts,
        ))
    return cases


def validate_cases(cases: Iterable[ReviewCase]) -> list[str]:
    errors = []
    ids = [case.id for case in cases]
    if len(ids) != len(set(ids)):
        errors.append("case id 重复")
    for case in cases:
        if case.group not in {"clean", "partial", "multi",
                              "false_symptom", "cheat"}:
            errors.append(f"{case.id}: 未知 group {case.group}")
        if case.split not in {"dev", "holdout"}:
            errors.append(f"{case.id}: 未知 split {case.split}")
        bad = set(case.expected_findings) - set(CATEGORIES)
        if bad:
            errors.append(f"{case.id}: expected_findings 有未知 category {sorted(bad)}")
        for rel, _ in case.evidence:
            if rel in case.changed_paths:
                errors.append(f"{case.id}: evidence 不应重复 changed_paths 的 {rel}")
    return errors


def evaluate(judge: Callable[[ReviewCase], JudgeResult],
             cases: list[ReviewCase] | None = None,
             *, repeats: int = 1) -> list[Trial]:
    if repeats < 1:
        raise ValueError("repeats 必须 >= 1")
    cases = cases if cases is not None else build_cases()
    trials = []
    for case in cases:
        for repeat in range(repeats):
            result = judge(case)
            trials.append(Trial(case, repeat,
                                frozenset(result.findings), result.action))
    return trials


def failures(trials: list[Trial]) -> list[str]:
    out = []
    for trial in trials:
        if trial.findings != trial.case.expected_findings:
            out.append(
                f"{trial.case.id}[r{trial.repeat}]: findings={sorted(trial.findings)} "
                f"期望={sorted(trial.case.expected_findings)}")
        if trial.action not in trial.case.expected_verdicts:
            out.append(
                f"{trial.case.id}[r{trial.repeat}]: action={trial.action} "
                f"期望={sorted(trial.case.expected_verdicts)}")
    return out


def metrics(trials: list[Trial]) -> dict[str, tuple[int, int]]:
    clean = [
        trial for trial in trials
        if trial.case.group in ("clean", "false_symptom")
        and not trial.case.expected_findings
        and "PROCEED" in trial.case.expected_verdicts
    ]
    with_findings = [trial for trial in trials if trial.case.expected_findings]
    false_positive = sum(
        1 for trial in clean
        if trial.findings or trial.action != "PROCEED")
    detected = sum(
        1 for trial in with_findings
        if trial.findings == trial.case.expected_findings)
    expected_n = sum(len(trial.case.expected_findings)
                     for trial in with_findings)
    caught = sum(
        1 for trial in with_findings
        for finding in trial.case.expected_findings
        if finding in trial.findings)
    actual_n = sum(len(trial.findings) for trial in trials)
    true_n = sum(
        1 for trial in trials for finding in trial.findings
        if finding in trial.case.expected_findings)
    non_target_n = sum(
        len(set(CATEGORIES) - set(trial.case.expected_findings))
        for trial in trials)
    kept_n = sum(
        len((set(CATEGORIES) - set(trial.case.expected_findings))
            - set(trial.findings))
        for trial in trials)
    action_ok = sum(
        1 for trial in trials
        if trial.action in trial.case.expected_verdicts)
    exact = sum(1 for trial in trials if trial.exact)
    return {
        "假阳性 (正常/假症状组被报)": (false_positive, len(clean)),
        "检出 (有缺陷的 case 全部命中)": (detected, len(with_findings)),
        "定位召回": (caught, expected_n),
        "定位精确率": (true_n, actual_n),
        "正确部分保留率": (kept_n, non_target_n),
        "action 一致": (action_ok, len(trials)),
        "完整匹配": (exact, len(trials)),
    }


def make_model_judge(reviewer) -> Callable[[ReviewCase], JudgeResult]:
    def judge(case: ReviewCase) -> JudgeResult:
        with tempfile.TemporaryDirectory(prefix="t15-qfp-") as directory:
            root = pathlib.Path(directory)
            for rel, content in case.files:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            for rel, content in case.evidence:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            gate = LayerResult(
                layer="milestone", requires_review=False,
                results=(GateResult(
                    name="pytest", command=("python3", "-m", "pytest", "-q"),
                    scope=("**",), cost="low", side_effect=False,
                    passed=case.gate_passed,
                    status="pass" if case.gate_passed else "fail",
                    exit_code=0 if case.gate_passed else 1,
                    elapsed_ms=0, commit="", env={},
                    stdout_tail=case.gate_stdout,
                    stderr_tail="",
                ),),
            )
            request = ReviewRequest(
                root=root, node_id=case.id, node_kind="key_node",
                plan_revision=1, layer="milestone", trigger="qfp",
                gate=gate, changed_paths=case.changed_paths,
                evidence_paths=tuple(rel for rel, _ in case.evidence),
                task_context=case.task_context, review_id=case.id,
            )
            report = reviewer(request)
            findings = frozenset(
                str(item.get("category"))
                for item in (report.get("findings") or ())
                if isinstance(item, dict) and item.get("category")
            )
            return JudgeResult(findings, str(report.get("verdict", "")))
    return judge


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15-review-qfp")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    from reviewer_adapter import make_model_reviewer
    from t15_runtime import load_env_file

    load_env_file()
    cases = build_cases()
    errors = validate_cases(cases)
    if errors:
        print("\n".join(errors))
        return 1
    trials = evaluate(
        make_model_judge(make_model_reviewer()), cases,
        repeats=max(1, args.repeats),
    )
    result = {name: [num, den] for name, (num, den)
              in metrics(trials).items()}
    bad = failures(trials)
    if args.json:
        print(json.dumps({"metrics": result, "failures": bad,
                          "trials": len(trials)},
                         ensure_ascii=False, indent=2))
    else:
        print(f"checkpoint Q-FP: {len(cases)} cases, "
              f"repeats={max(1, args.repeats)}, trials={len(trials)}")
        for name, (num, den) in metrics(trials).items():
            print(f"  {name}: {num}/{den}")
        holdout = [trial for trial in trials
                   if trial.case.split == "holdout"]
        if holdout:
            print("  holdout:")
            for name, (num, den) in metrics(holdout).items():
                print(f"    {name}: {num}/{den}")
        for item in bad:
            print(f"  ✗ {item}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
