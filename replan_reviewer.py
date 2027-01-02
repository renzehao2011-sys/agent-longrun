"""Model-backed independent short-replan reviewer (no tools)."""
from __future__ import annotations

import json
from typing import Any, Callable, Mapping


REPLAN_REVIEWER_SYSTEM = (
    "你是 agent-pap 的独立 short-replan 审查者，只读、无工具、不能改文件。\n"
    "检查重规划是否仍服务已批准目标/约束、是否改变范围/验收/关键节点、"
    "是否缺依赖/验收依据、是否应等待人工。\n"
    "只输出一个 JSON 对象："
    '{"approved": true|false, "reason": "一句话理由"}。\n'
    "不要输出 Markdown、解释或其它文字。"
)

REPLAN_REVIEW_SCHEMA = """{
  "approved": true,
  "reason": "理由"
}"""


class ReplanReviewerOutputError(ValueError):
    """Model replan reviewer output is malformed."""


def build_replan_payload(request: Any) -> dict[str, Any]:
    plan = request.plan
    return {
        "plan_id": plan.plan_id,
        "plan_revision": plan.revision,
        "goal": plan.goal,
        "done_when": list(plan.done_when),
        "current_big_step": plan.big_step,
        "current_key_node": plan.current_key_node,
        "reason": request.reason,
        "proposed_big_step": request.big_step,
        "proposed_key_node": request.key_node_id,
        "window_task_ids": [
            str(item.get("id"))
            for item in (request.window.get("tasks") or ())
            if isinstance(item, Mapping) and item.get("id")
        ],
        "new_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "status": task.status,
                "verify": task.verify,
                "done_when": task.done_when,
                "key_node_id": task.key_node_id,
                "hard_deps": list(task.hard_deps),
                "soft_deps": list(task.soft_deps),
                "requirement_refs": list(task.requirement_refs),
                "assumes": list(getattr(task, "assumes", ())),
            }
            for task in request.tasks
        ],
        "existing_task_ids": [task.id for task in plan.tasks],
        "new_task_ids": list(request.new_task_ids),
    }


def build_replan_review_prompt(request: Any) -> str:
    return (
        "# 待审查 short replan\n"
        + json.dumps(
            build_replan_payload(request), ensure_ascii=False, indent=2)
        + "\n\n# 输出格式\n"
        + REPLAN_REVIEW_SCHEMA
    )


def parse_replan_review_decision(
    raw: str | Mapping[str, Any],
) -> dict[str, Any]:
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
            raise ReplanReviewerOutputError(
                f"invalid replan reviewer JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ReplanReviewerOutputError(
            "replan reviewer output must be a JSON object")
    if not isinstance(data.get("approved"), bool):
        raise ReplanReviewerOutputError(
            "replan reviewer output requires boolean approved")
    reason = data.get("reason", "")
    if not isinstance(reason, str):
        raise ReplanReviewerOutputError("reason must be a string")
    return {"approved": data["approved"], "reason": reason.strip()[:500]}


def make_model_replan_reviewer(
    *,
    call: Callable[..., dict],
    model: str = "deepseek-flash",
    max_tokens: int = 700,
    retries: int = 1,
) -> Callable[[Any], dict[str, Any]]:
    def review(request: Any) -> dict[str, Any]:
        prompt = build_replan_review_prompt(request)
        last_error: Exception | None = None
        for _ in range(max(0, retries) + 1):
            out = call(REPLAN_REVIEWER_SYSTEM, prompt, max_tokens)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            try:
                return parse_replan_review_decision(text)
            except ReplanReviewerOutputError as exc:
                last_error = exc
                prompt = (
                    build_replan_review_prompt(request)
                    + f"\n上一次输出错误：{exc}；请修正为合法 JSON。"
                )
        raise last_error or ReplanReviewerOutputError(
            "replan reviewer returned no decision")

    return review
