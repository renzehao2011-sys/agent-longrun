"""Model-backed checkpoint reviewer adapter.

This creates a separate, read-only model context for O4 review. It does not
edit files; its JSON output is still validated by checkpoint_review before
being accepted.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import pathlib
from dataclasses import asdict, is_dataclass
from typing import Any, Callable, Mapping

from agent_pap import import_agent_pap
from checkpoint_review import (
    ReviewRequest,
    ReviewValidationError,
    validate_review_report,
)

REVIEWER_SYSTEM = (
    "你是 agent-pap 的独立只读审查者，不是生产者。\n"
    "只输出一个 JSON 对象，不要 Markdown、解释或代码块外文字。\n"
    "你只读原始证据，不能改文件、不能提交、不能递归再开审查者。\n"
    "注意区分 evidence 和推断；找不到证据的结论必须写进 unverified；"
    "未检查的范围写进 not_reviewed。\n"
    "审查代码时必须先把 task_context 中的验收判据与文件内容逐项对照；"
    "门禁通过/测试通过不能代替语义正确性。"
    "测试通过但实现与任务判据矛盾时，至少要报 correctness 或 requirement，"
    "不能因此给 PROCEED。\n"
    "实现行为与明确验收判据不符时优先报 correctness；requirement 用于"
    "需求缺失/冲突，不要用它替代实现错误。门禁已通过且 task_context 明确"
    "测试证据不在本节点范围时，不要额外报 test-evidence。\n"
    "枚举必须精确使用：category 只能是 correctness / requirement / scope / "
    "test-evidence / claim / security / assumption；"
    "severity 只能是 blocker / major / minor；"
    "verdict 只能是 PROCEED / ASK_ME / REVERT / NARROW / BLOCK；"
    "assumption_check.status 只能是 intact / weakened / invalidated / unknown。\n"
    "必须给出当前节点产物清单、哪里错/为什么错/怎么改/怎么复验、"
    "正确部分保留、假设检查、human_required 和 verdict。\n"
    "只对当前节点任务范围内的改动和直接影响下 verdict；"
    "范围外的既有缺陷写进 not_reviewed/unverified，"
    "除非本次改动使其恶化，否则不要因此阻塞当前节点。\n"
    "输入没有提供 claim/decision 记录时，不要把‘没有记录’本身报成"
    " claim/assumption finding；把缺失写进 not_reviewed/unverified。\n"
    "有 blocker、门禁 fail 或 assumption invalidated 时 verdict 不能是 PROCEED。"
)

REVIEW_SCHEMA = """{
  "protocol": "checkpoint-review-v1",
  "review_id": "R1",
  "reviewer": {"model": "...", "session": "...", "readonly": true},
  "node": {"id": "M1", "kind": "milestone", "plan_revision": 1},
  "gate": {"status": "pass", "evidence_refs": ["..."]},
  "artifacts": [{"path": "...", "content_hash": "sha256:...",
                 "change": "...", "task_ids": [], "evidence_refs": []}],
  "findings": [{"id": "F1", "category": "correctness",
                "severity": "blocker", "location": "file#symbol",
                "wrong": "观察到什么", "why": "原因/影响",
                "fix": "具体怎么改", "reverify": "复验命令",
                "evidence_refs": ["..."], "related_decision": ""}],
  "preserve": [{"item": "已正确部分", "reason": "...", "evidence_refs": []}],
  "assumption_check": [{"decision_id": "D1", "basis_ref": "...",
                        "status": "intact", "note": ""}],
  "not_reviewed": [{"scope": "...", "reason": "..."}],
  "unverified": [{"claim": "...", "reason": "..."}],
  "human_required": false,
  "verdict": "PROCEED",
  "summary": "一句话结论"
}"""


class ReviewerOutputError(ValueError):
    """Model reviewer output is not a JSON object."""


def _default_call(model: str) -> Callable[..., dict]:
    import_agent_pap()
    llm = importlib.import_module("pap.llm")
    return lambda system, user, budget: llm.call(
        model, str(system).encode("utf-8"), user, budget)


def _gate_dict(result: Any) -> dict:
    if is_dataclass(result) and not isinstance(result, type):
        return asdict(result)
    return vars(result)


def _files(root: pathlib.Path,
           changed_paths: tuple[str, ...]) -> tuple[list[dict], list[dict]]:
    artifacts = []
    source = []
    for rel in changed_paths:
        path = root / rel
        if not path.is_file():
            source.append({"path": rel, "exists": False})
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")[:12000]
        except UnicodeDecodeError:
            text = raw[:4000].decode("utf-8", errors="replace")
        digest = hashlib.sha256(raw).hexdigest()
        artifacts.append({"path": rel, "content_hash": f"sha256:{digest}"})
        source.append({
            "path": rel, "content_hash": f"sha256:{digest}",
            "content_excerpt": text,
        })
    return artifacts, source


def build_review_prompt(request: ReviewRequest) -> str:
    artifacts, source = _files(
        pathlib.Path(request.root), tuple(request.changed_paths))
    gate = {
        "layer": request.gate.layer,
        "requires_review": request.gate.requires_review,
        "results": [_gate_dict(result) for result in request.gate.results],
    }
    return (
        f"# 节点\nid={request.node_id} kind={request.node_kind} "
        f"plan_revision={request.plan_revision} trigger={request.trigger} "
        f"review_id={request.review_id or '由你生成'}\n\n"
        f"# 本节点任务与允许范围\n"
        f"{request.task_context or '（未提供；按仓库证据审查）'}\n\n"
        f"# 全量门禁原始结果\n{json.dumps(gate, ensure_ascii=False, indent=2)}\n\n"
        f"# 当前节点产物清单（必须出现在 artifacts）\n"
        f"{json.dumps(artifacts, ensure_ascii=False, indent=2)}\n\n"
        f"# 原始文件证据（只读；每文件截断到 4000 字符）\n"
        f"{json.dumps(source, ensure_ascii=False, indent=2)}\n\n"
        f"# 输出契约\n{REVIEW_SCHEMA}\n"
        "findings 可以为空；即使 findings 为空，artifacts 也必须列出"
        "当前节点的产物（path + content_hash）。\n"
        "enums:\n"
        "- category: correctness, requirement, scope, test-evidence, claim, security, assumption\n"
        "- severity: blocker, major, minor\n"
        "- verdict: PROCEED, ASK_ME, REVERT, NARROW, BLOCK\n"
        "- assumption_check.status: intact, weakened, invalidated, unknown\n"
        "只基于上面的原始证据审查；不要假装看过未提供的内容。"
    )


def _json_object(text: str) -> Mapping:
    if not isinstance(text, str):
        raise ReviewerOutputError("reviewer response must be text")
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ReviewerOutputError("no JSON object found in reviewer response")
    try:
        parsed = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ReviewerOutputError(f"invalid reviewer JSON: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise ReviewerOutputError("reviewer response must be an object")
    return parsed


def make_model_reviewer(call: Callable[..., dict] | None = None,
                        model: str = "deepseek-flash",
                        max_tokens: int = 2200,
                        retries: int = 2) -> Callable[[ReviewRequest], Mapping]:
    fn = call or _default_call(model)

    def reviewer(request: ReviewRequest) -> Mapping:
        base_prompt = build_review_prompt(request)
        prompt = base_prompt
        last_error: Exception | None = None
        for attempt in range(max(0, retries) + 1):
            out = fn(REVIEWER_SYSTEM, prompt, max_tokens)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            try:
                report = _json_object(text)
                if request.review_id:
                    report = dict(report)
                    report["review_id"] = request.review_id
                validate_review_report(report, gate_passed=request.gate.passed)
                return report
            except (ReviewerOutputError, ReviewValidationError) as exc:
                last_error = exc
                if attempt >= max(0, retries):
                    raise
                prompt = (
                    base_prompt
                    + "\n\n# 上一次输出未通过校验\n"
                    + str(exc)
                    + "\n请只返回修正后的 JSON 对象；上一条输出节选：\n"
                    + text[:4000]
                )
        raise last_error or ReviewerOutputError("reviewer returned no report")

    return reviewer
