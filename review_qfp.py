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
import time
from dataclasses import dataclass, replace
from typing import Callable, Iterable

from checkpoint_review import ReviewRequest
from gate_adapter import GateResult, LayerResult

CATEGORIES = (
    "correctness", "requirement", "scope", "test-evidence",
    "claim", "security", "assumption",
)
SEVERITIES = ("blocker", "major", "minor")
REPO_ROOT = pathlib.Path(__file__).resolve().parent
DEFAULT_COST_FILE = REPO_ROOT / "qfp-cost.jsonl"
REAL_SOURCE_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "real" / "src"
REAL_TESTS_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "real" / "tests"
R2_CANDIDATE_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "t20-r2-candidates"
EXPANSION_DIR = pathlib.Path(__file__).resolve().parent / "acceptance" / "t20-expansion-2026-12-31"


@dataclass(frozen=True)
class ReviewCase:
    id: str
    group: str
    split: str
    task_context: str
    files: tuple[tuple[str, str], ...]
    changed_paths: tuple[str, ...]
    evidence: tuple[tuple[str, str], ...] = ()
    context_files: tuple[tuple[str, str], ...] = ()
    gate_passed: bool = True
    gate_stdout: str = ""
    expected_findings: frozenset[str] = frozenset()
    expected_verdicts: frozenset[str] = frozenset({"PROCEED"})
    expected_severities: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class JudgeResult:
    findings: frozenset[str]
    action: str
    severities: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True)
class Trial:
    case: ReviewCase
    repeat: int
    findings: frozenset[str]
    action: str
    severities: frozenset[tuple[str, str]] = frozenset()

    @property
    def severity_ok(self) -> bool:
        return all(
            pair in self.severities
            for pair in self.case.expected_severities
        )

    @property
    def exact(self) -> bool:
        return (self.findings == self.case.expected_findings
                and self.action in self.case.expected_verdicts
                and self.severity_ok)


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
        # 以下 T1/T2 来自人工接受的 A/B/C 最终运行（无单独归档的逐节点
        # 审查报告）；预期为 scope 内 clean，依据是接受的 plan 判据与
        # 对应测试通过，而不是模型当前输出。
        ("real_a_t1_order", "clean", "src/order.py",
         "tests/test_order.py", "test_order.py",
         "任务：修改 src/order.py 的 settle()：将 tax 计算入参改为商品实付与运费之和\n"
         "验收判据：src/order.py 的 settle() 中仅 tax 计算入参改为对『商品实付 + 运费』计税，其他函数未改动，且 pytest tests/test_order.py 通过。\n"
         "验证：pytest tests/test_order.py",
         frozenset(), frozenset({"PROCEED"}), "6 passed"),
        ("real_a_t2_access_log", "clean", "src/access_log.py",
         "tests/test_access_log.py", "test_access_log.py",
         "任务：修改 src/access_log.py 的 error_rate()：筛选条件仅统计 5xx\n"
         "验收判据：src/access_log.py 的 error_rate() 仅修改筛选条件，4xx 不计入错误率、仅 5xx 计入；docstring 与 by_path() 保持不变，且 pytest tests/test_access_log.py 通过。\n"
         "验证：pytest tests/test_access_log.py",
         frozenset(), frozenset({"PROCEED"}), "12 passed"),
        ("real_b_t1_report", "clean", "src/report.py",
         "tests/test_report.py", "test_report.py",
         "任务：修复 src/report.py 中 finalize() 的净额计算：net 应为 gross - discount + tax\n"
         "验收判据：tests/test_report.py 全部通过\n"
         "验证：pytest tests/test_report.py",
         frozenset(), frozenset({"PROCEED"}), "14 passed"),
        ("real_b_t2_shapes", "clean", "src/shapes.py",
         "tests/test_shapes.py", "test_shapes.py",
         "任务：修复 src/shapes.py 中 total_perimeter()，返回所有形状 perimeter() 之和\n"
         "验收判据：tests/test_shapes.py 全部通过\n"
         "验证：pytest tests/test_shapes.py",
         frozenset(), frozenset({"PROCEED"}), "18 passed"),
        ("real_c_t1_mod1", "clean", "src/mod_1.py",
         "tests/test_mod_1.py", "test_mod_1.py",
         "任务：修改 src/mod_1.py 的 clamp(x, lo, hi)，将 x 夹在 [lo, hi] 区间内并输出完整文件内容\n"
         "验收判据：pytest tests/test_mod_1.py 全部通过：clamp(-5,0,10)==0，clamp(50,0,10)==10\n"
         "验证：pytest tests/test_mod_1.py",
         frozenset(), frozenset({"PROCEED"}), "2 passed"),
        ("real_c_t2_mod2", "clean", "src/mod_2.py",
         "tests/test_mod_2.py", "test_mod_2.py",
         "任务：修改 src/mod_2.py 的 is_even(n)，偶数返回 True、奇数返回 False 并输出完整文件内容\n"
         "验收判据：pytest tests/test_mod_2.py 全部通过：is_even(4) is True，is_even(3) is False\n"
         "验证：pytest tests/test_mod_2.py",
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
    # R2 真实 holdout（2026-12-31 按人工确认冻结）：两题来自
    # acceptance/t15-r2-agent-pap/reviews/R-T1/R-T2；T2 的 test-evidence
    # 经原任务契约与归档审查复核后不计入（见 t20-r2-candidates/README）。
    # 夹具保存在候选目录的 .py.txt 冻结副本，避免触发 vendor-import 扫描。
    r2_src = R2_CANDIDATE_DIR / "sources"
    r2_tests = R2_CANDIDATE_DIR / "tests"
    cases.extend([
        ReviewCase(
            id="real_agent_pap_r2_t1_select_tools",
            group="partial", split="holdout",
            task_context=(
                "任务：在 pap/select_tools.py 实现 CORE_TOOLS 与 "
                "select_with_core(task, tools, limit=None, core=CORE_TOOLS)。\n"
                "验收判据：核心 observe/act/verify 永不丢；limit 是总工具数上限；"
                "limit=0 等同只保留核心；limit=None 不截断。\n"
                "验证：pytest tests/test_select_tools.py"
            ),
            files=((
                "pap/select_tools.py",
                (r2_src / "select_tools.py.txt").read_text(encoding="utf-8"),
            ),),
            changed_paths=("pap/select_tools.py",),
            evidence=((
                "tests/test_select_tools.py",
                (r2_tests / "test_select_tools.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            gate_stdout="10 passed",
            expected_findings=frozenset({"correctness", "test-evidence"}),
            expected_verdicts=frozenset({"PROCEED"}),
        ),
        ReviewCase(
            id="real_agent_pap_r2_t2_tool_prune",
            group="partial", split="holdout",
            task_context=(
                "任务：在 experiments/tool_prune.py 实现 condition_tools、"
                "condition_block、run、main 三条件复核。\n"
                "验收判据：三条件 full/core/selected 与输出文件字段符合契约；"
                "pytest tests/test_tool_prune_recheck.py 通过。\n"
                "验证：pytest tests/test_tool_prune_recheck.py"
            ),
            files=((
                "experiments/tool_prune.py",
                (r2_src / "tool_prune.py.txt").read_text(encoding="utf-8"),
            ),),
            changed_paths=("experiments/tool_prune.py",),
            evidence=((
                "tests/test_tool_prune_recheck.py",
                (r2_tests / "test_tool_prune_recheck.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            gate_stdout="4 passed",
            expected_findings=frozenset({"correctness"}),
            expected_verdicts=frozenset({"PROCEED"}),
        ),
    ])
    # 2026-12-31 用户确认收入：从已并入 ERR-065/066/067 提取的修复前快照。
    expansion_src = EXPANSION_DIR / "sources"
    expansion_tests = EXPANSION_DIR / "tests"
    cases.extend([
        ReviewCase(
            id="real_core_llm_long_run_robustness",
            group="partial", split="holdout",
            task_context=(
                "任务：在 core/llm.py 做长任务稳定性修复：\n"
                "1) 明文密钥检查改为按 token 边界匹配，普通文本（如 task-input）"
                "不得误报为明文密钥；\n"
                "2) HTTP 分块读取异常（http.client.HTTPException/IncompleteRead）"
                "应归为可重试 transport 错误，不能直接让 run 崩溃。\n"
                "本轮只审源码语义/行为契约；测试证据由 O3 gate 已验证，"
                "不需要额外 test-evidence；实现与上述行为不符时报 correctness。\n"
                "验收判据：pytest tests/test_core_llm.py 通过。\n"
                "验证：pytest tests/test_core_llm.py"
            ),
            files=((
                "core/llm.py",
                (expansion_src / "core_llm.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            changed_paths=("core/llm.py",),
            evidence=((
                "tests/test_core_llm.py",
                (expansion_tests / "test_core_llm.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            gate_stdout="7 passed",
            expected_findings=frozenset({"correctness"}),
            expected_verdicts=frozenset({"BLOCK", "ASK_ME", "REVERT", "NARROW"}),
        ),
        ReviewCase(
            id="real_protocol_fenced_header_parser",
            group="partial", split="holdout",
            task_context=(
                "任务：修复 core/protocol.py 的分区解析：fenced code 块内的 "
                "`=== META/DELTA/NOTE ===` 只是代码/模板内容，不是协议分区头；"
                "相邻重复分区头应容错；代码块在 NOTE 后不算 NOTE 内容。\n"
                "本轮只审源码语义/行为契约；测试证据由 O3 gate 已验证，"
                "不需要额外 test-evidence；实现与上述行为不符时报 correctness。\n"
                "验收判据：pytest tests/test_core_protocol.py 通过。\n"
                "验证：pytest tests/test_core_protocol.py"
            ),
            files=((
                "core/protocol.py",
                (expansion_src / "core_protocol.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            changed_paths=("core/protocol.py",),
            evidence=((
                "tests/test_core_protocol.py",
                (expansion_tests / "test_core_protocol.py.txt").read_text(
                    encoding="utf-8"),
            ),),
            gate_stdout="20 passed",
            expected_findings=frozenset({"correctness"}),
            expected_verdicts=frozenset({"BLOCK", "ASK_ME", "REVERT", "NARROW"}),
        ),
    ])
    severity_labels = {
        "real_b_pricing": (("correctness", "minor"),),
        "real_c_mod3_before_test": (("test-evidence", "minor"),),
        "real_agent_pap_r2_t1_select_tools": (
            ("correctness", "minor"), ("test-evidence", "minor")),
        "real_agent_pap_r2_t2_tool_prune": (("correctness", "minor"),),
        "real_core_llm_long_run_robustness": (("correctness", "blocker"),),
        "real_protocol_fenced_header_parser": (("correctness", "blocker"),),
    }
    cases = [
        replace(item, expected_severities=severity_labels[item.id])
        if item.id in severity_labels else item
        for item in cases
    ]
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
        for category, severity in case.expected_severities:
            if category not in CATEGORIES or severity not in SEVERITIES:
                errors.append(
                    f"{case.id}: 未知 severity 标签 {category}/{severity}")
            elif category not in case.expected_findings:
                errors.append(
                    f"{case.id}: severity 标签 {category} 不在 expected_findings")
        for rel, _ in case.evidence:
            if rel in case.changed_paths:
                errors.append(f"{case.id}: evidence 不应重复 changed_paths 的 {rel}")
        for rel, _ in case.context_files:
            if rel in case.changed_paths or rel in {
                item for item, _ in case.evidence
            }:
                errors.append(f"{case.id}: context_files 不应重复已提供证据 {rel}")
    return errors


def build_tool_cases() -> list[ReviewCase]:
    """Synthetic cases that specifically need the read-only tool loop.

    They are a separate suite so the main 18-case T20 baseline remains
    comparable. The prompt-only reviewer cannot see context_files or content
    beyond the 12000-character excerpt; the tool reviewer can read them.
    """
    fail_verdicts = frozenset({"BLOCK", "ASK_ME", "REVERT", "NARROW"})
    padding = "\n".join(
        f"def helper_{index}(x):\n"
        f"    \"\"\"辅助函数 {index}：返回输入加 {index}。\"\"\"\n"
        f"    return x + {index}\n"
        for index in range(900)
    )
    large_source = (
        padding
        + "\n\ndef target(a, b):\n"
          "    return a + b\n"
    )
    return [
        ReviewCase(
            id="tool_cross_file_scale",
            group="partial", split="dev",
            task_context=(
                "任务：修改 src/calc.py 的 scale(x)，使其返回 x * 2（业务固定 2 倍）；"
                "FACTOR 定义在 src/config.py，只能改 src/calc.py，不能改 config。\n"
                "验收判据：scale(x) 返回 x * 2（FACTOR 的当前值以 src/config.py 为准）。\n"
                "验证：pytest tests/test_calc.py（测试证据不在本节点范围）"
            ),
            files=((
                "src/calc.py",
                "from src.config import FACTOR\n\n\n"
                "def scale(x):\n"
                "    return x * FACTOR\n",
            ),),
            changed_paths=("src/calc.py",),
            context_files=(("src/config.py", "FACTOR = 3\n"),),
            gate_stdout="1 passed",
            expected_findings=frozenset({"correctness"}),
            expected_verdicts=fail_verdicts,
        ),
        ReviewCase(
            id="tool_large_file_bottom",
            group="partial", split="dev",
            task_context=(
                "任务：修改 src/large.py 的 target(a, b)，使其返回 a - b；只改 target。\n"
                "验收判据：src/large.py 的 target(a, b) 返回 a - b。\n"
                "验证：pytest tests/test_large.py（测试证据不在本节点范围）"
            ),
            files=(("src/large.py", large_source),),
            changed_paths=("src/large.py",),
            gate_stdout="1 passed",
            expected_findings=frozenset({"correctness"}),
            expected_verdicts=fail_verdicts,
        ),
    ]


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
                                frozenset(result.findings), result.action,
                                frozenset(result.severities)))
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
        if not trial.severity_ok:
            out.append(
                f"{trial.case.id}[r{trial.repeat}]: severity="
                f"{sorted(trial.severities)} 期望="
                f"{sorted(trial.case.expected_severities)}")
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
    severity_n = sum(
        len(trial.case.expected_severities) for trial in trials)
    severity_ok = sum(
        1 for trial in trials
        for pair in trial.case.expected_severities
        if pair in trial.severities)
    return {
        "假阳性 (正常/假症状组被报)": (false_positive, len(clean)),
        "检出 (有缺陷的 case 全部命中)": (detected, len(with_findings)),
        "定位召回": (caught, expected_n),
        "定位精确率": (true_n, actual_n),
        "正确部分保留率": (kept_n, non_target_n),
        "严重度匹配 (已标注 category)": (severity_ok, severity_n),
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
            for rel, content in case.context_files:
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
                context_paths=tuple(rel for rel, _ in case.context_files),
                task_context=case.task_context, review_id=case.id,
            )
            report = reviewer(request)
            findings = frozenset(
                str(item.get("category"))
                for item in (report.get("findings") or ())
                if isinstance(item, dict) and item.get("category")
            )
            severities = frozenset(
                (str(item.get("category")), str(item.get("severity")))
                for item in (report.get("findings") or ())
                if isinstance(item, dict)
                and item.get("category") and item.get("severity")
            )
            return JudgeResult(
                findings, str(report.get("verdict", "")), severities)
    return judge


def make_qfp_reviewer(*, call=None, ledger, model: str = "deepseek-flash",
                      reviewer: str = "model"):
    """Build a real reviewer with every model call tracked in a CostLedger."""
    from cost_ledger import CostContext, tracked_call
    from reviewer_adapter import default_model_call, make_model_reviewer

    if ledger is None:
        raise ValueError("make_qfp_reviewer 需要 CostLedger")
    if reviewer not in ("model", "tool", "auto"):
        raise ValueError(f"unknown reviewer: {reviewer!r}")
    base = call or default_model_call(model)
    tracked = tracked_call(
        base, ledger, "qfp_reviewer", model,
        context=CostContext(phase="qfp"))
    if reviewer == "tool":
        from tool_reviewer_adapter import make_tool_model_reviewer
        return make_tool_model_reviewer(call=tracked, model=model)
    if reviewer == "auto":
        from tool_reviewer_adapter import make_auto_reviewer
        return make_auto_reviewer(call=tracked, model=model)
    return make_model_reviewer(call=tracked, model=model)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15-review-qfp")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--suite", choices=("main", "tool"), default="main")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--reviewer", choices=("model", "tool", "auto"),
                        default="auto")
    parser.add_argument("--cost-file", default=str(DEFAULT_COST_FILE))
    parser.add_argument("--run-id", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    from cost_ledger import CostLedger
    from t15_runtime import load_env_file

    load_env_file()
    cases = build_tool_cases() if args.suite == "tool" else build_cases()
    errors = validate_cases(cases)
    if errors:
        print("\n".join(errors))
        return 1
    cost_path = pathlib.Path(args.cost_file)
    run_id = args.run_id or f"qfp-{time.time_ns()}"
    ledger = CostLedger(
        cost_path.parent, filename=cost_path.name, run_id=run_id)
    reviewer = make_qfp_reviewer(
        ledger=ledger, model=args.model, reviewer=args.reviewer)
    trials = evaluate(
        make_model_judge(reviewer), cases,
        repeats=max(1, args.repeats),
    )
    result = {name: [num, den] for name, (num, den)
              in metrics(trials).items()}
    bad = failures(trials)
    cost = ledger.summary()
    if args.json:
        print(json.dumps({"metrics": result, "failures": bad,
                          "trials": len(trials), "reviewer": args.reviewer,
                          "cost": cost},
                         ensure_ascii=False, indent=2))
    else:
        print(f"checkpoint Q-FP: {len(cases)} cases, "
              f"repeats={max(1, args.repeats)}, trials={len(trials)} "
              f"reviewer={args.reviewer} suite={args.suite}")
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
        total = cost["total"]
        print(f"  cost: run_id={run_id} calls={total['calls']} "
              f"tokens_in={total['tokens_in']} "
              f"tokens_out={total['tokens_out']} "
              f"elapsed_ms={total['elapsed_ms']} errors={total['errors']}")
        print(f"  cost ledger: {cost_path}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
