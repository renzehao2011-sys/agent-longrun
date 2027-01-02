"""Model-backed O6 decision reviewer (no tools).

The reviewer only proposes option ids for a DecisionReviewPackage; the driver
validates the answers and applies the existing DecisionQueue/rework path.
"""
from __future__ import annotations

import json
from typing import Any, Callable, Mapping

from decision_gate import DecisionReviewPackage


DECISION_REVIEWER_SYSTEM = (
    "你是 agent-pap 的独立决策审查者，只做决策建议，不改文件、不调用工具。\n"
    "只输出一个 JSON 对象，键是 package 里的每个决策 id，值是该决策的合法"
    " option id；不要输出 Markdown、解释或其它文字。\n"
    "必须为 package.decisions 中的每个决策给出一个 option id，不能遗漏；"
    "没有决策时输出 {}。\n"
    "保守选择：证据不足时选 recommendation；不可逆/高风险项要说明证据不足"
    "只能阻塞，不要替用户做不可逆决定。"
)


class DecisionReviewerOutputError(ValueError):
    """Model decision reviewer output is missing/invalid."""


def _payload(package: DecisionReviewPackage) -> dict[str, Any]:
    decisions = []
    for decision in package.decisions:
        decisions.append({
            "id": decision.id,
            "title": decision.title,
            "question": decision.question,
            "options": [
                {"id": option.id, "summary": option.summary}
                for option in decision.options
            ],
            "recommendation": decision.recommendation,
            "confidence": decision.confidence,
            "confidence_summary": decision.confidence_summary,
            "basis_status": decision.basis_status,
            "impact": decision.impact,
            "reversibility": decision.reversibility,
            "mode": decision.mode,
            "assumption": decision.assumption,
            "affected": list(decision.affected),
        })
    return {
        "trigger": {
            "kind": package.trigger.kind,
            "reason": package.trigger.reason,
            "decision_ids": list(package.trigger.decision_ids),
            "pending_not_due": list(package.trigger.pending_not_due),
        },
        "decisions": decisions,
    }


def build_decision_review_prompt(package: DecisionReviewPackage) -> str:
    return (
        "# 待复核决策包\n"
        + json.dumps(_payload(package), ensure_ascii=False, indent=2)
        + "\n\n# 输出格式\n"
        '只输出 JSON 对象，例如 {"D1": "A", "D2": "B"}；'
        "必须覆盖 decisions 中全部决策 id。"
    )


def parse_decision_answers(
    raw: str | Mapping[str, Any],
    package: DecisionReviewPackage,
) -> dict[str, str]:
    if isinstance(raw, Mapping):
        data: Any = dict(raw)
    else:
        text = str(raw).strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise DecisionReviewerOutputError(
                f"invalid decision reviewer JSON: {exc.msg}") from exc
        if isinstance(data, dict) and isinstance(data.get("answers"), dict):
            data = data["answers"]
    if not isinstance(data, dict):
        raise DecisionReviewerOutputError(
            "decision reviewer output must be a JSON object")
    expected = {decision.id: decision for decision in package.decisions}
    unknown = sorted(set(data) - set(expected))
    if unknown:
        raise DecisionReviewerOutputError(
            f"unknown decision ids: {unknown}")
    answers: dict[str, str] = {}
    for decision_id, decision in expected.items():
        choice = data.get(decision_id)
        if not isinstance(choice, str):
            raise DecisionReviewerOutputError(
                f"missing answer for {decision_id}")
        if choice not in {option.id for option in decision.options}:
            raise DecisionReviewerOutputError(
                f"invalid option for {decision_id}: {choice!r}")
        answers[decision_id] = choice
    return answers


def make_model_decision_reviewer(
    *,
    call: Callable[..., dict],
    model: str = "deepseek-flash",
    max_tokens: int = 1200,
    retries: int = 1,
) -> Callable[[DecisionReviewPackage], dict[str, str]]:
    def review(package: DecisionReviewPackage) -> dict[str, str]:
        if not package.decisions:
            return {}
        prompt = build_decision_review_prompt(package)
        last_error: Exception | None = None
        for _ in range(max(0, retries) + 1):
            out = call(
                DECISION_REVIEWER_SYSTEM, prompt, max_tokens)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            try:
                return parse_decision_answers(text, package)
            except DecisionReviewerOutputError as exc:
                last_error = exc
                prompt = (
                    build_decision_review_prompt(package)
                    + f"\n上一次输出错误：{exc}；请修正为合法 JSON。"
                )
        raise last_error or DecisionReviewerOutputError(
            "decision reviewer returned no answers")

    return review
