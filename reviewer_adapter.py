"""Model-backed checkpoint reviewer adapter.

This creates a separate, read-only model context for O4 review. It does not
edit files; its JSON output is still validated by checkpoint_review before
being accepted.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
from dataclasses import asdict, is_dataclass
from typing import Any, Callable, Mapping

from core.llm import call as llm_call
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
    "本次提供了只读测试/验证证据（evidence_paths）时，必须把验收判据中的"
    "关键行为逐项对照测试文件的实际断言；只有确实缺少验收要求的直接用例或"
    "断言时才报 test-evidence；测试文件已提供、通过且覆盖验收判据时不要报"
    " test-evidence。门禁 status=fail 本身就是验证证据失败，必须报"
    " test-evidence（除非 task_context 明确把测试证据排除在本节点范围），"
    "不要改报 requirement 或 claim。门禁通过且未提供测试文件时，不得仅因"
    "‘没有测试文件’报 test-evidence，把无法核对的内容写进"
    " not_reviewed/unverified。\n"
    "范围内发现的问题（包括 minor）都必须写进 findings；verdict=PROCEED "
    "不代表可以省略 minor，也不能为了让结论显得干净而删掉已确认的小问题。"
    "同一模块或同一语义口径下，与本次改动共享口径的未改函数/docstring/旧测试"
    "若与 task_context 冲突，也属于范围内的 correctness（至少 minor），"
    "即使测试通过或旧测试写着旧口径也要报出。\n"
    "verdict 只由是否需要阻断或人工取舍决定：本节点实现满足验收且改动正确时，"
    "同模块里可直接定位和修复的旧接口/docstring/旧测试口径不一致记为 minor"
    " finding 并给 PROCEED（可在 summary 说明后续处理），不要仅因此给"
    " ASK_ME；ASK_ME 留给真正需要用户在多个高影响方案间选择、需求缺失或"
    "不可逆决策的情况。\n"
    "只报在任务/代码约束下有实际可触发路径的问题；不要仅因非法、不可能输入"
    "或未要求的输入校验报 finding（例如 HTTP 状态码 600–999 这种无效值）；"
    "与同模块既有口径一致、且不影响任务判据的更宽条件不算缺陷，可写进"
    " not_reviewed/unverified。\n"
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


def default_model_call(model: str) -> Callable[..., dict]:
    return lambda system, user, budget: llm_call(
        model, str(system).encode("utf-8"), user, budget)


def _gate_dict(result: Any) -> dict:
    if is_dataclass(result) and not isinstance(result, type):
        return asdict(result)
    return vars(result)


MAX_EXCERPT_CHARS = 12000
MAX_BINARY_BYTES = 4000


def _review_file(root: pathlib.Path, rel: str) -> dict:
    """Read one evidence file without allowing paths outside the review root."""
    base = root.resolve()
    try:
        path = (root / rel).resolve()
        path.relative_to(base)
    except (OSError, ValueError):
        return {"path": rel, "exists": False, "error": "path outside review root"}
    if not path.is_file():
        return {"path": rel, "exists": False}
    raw = path.read_bytes()
    try:
        decoded = raw.decode("utf-8")
        text = decoded[:MAX_EXCERPT_CHARS]
        truncated = len(decoded) > len(text)
    except UnicodeDecodeError:
        text = raw[:MAX_BINARY_BYTES].decode("utf-8", errors="replace")
        truncated = len(raw) > MAX_BINARY_BYTES
    digest = hashlib.sha256(raw).hexdigest()
    entry = {
        "path": rel, "content_hash": f"sha256:{digest}",
        "content_excerpt": text,
    }
    if truncated:
        entry["truncated"] = True
    return entry


def _files(root: pathlib.Path,
           changed_paths: tuple[str, ...],
           evidence_paths: tuple[str, ...] = (),
           ) -> tuple[list[dict], list[dict], list[dict]]:
    artifacts = []
    source = []
    for rel in changed_paths:
        entry = _review_file(root, rel)
        if "content_hash" in entry:
            artifacts.append(
                {"path": rel, "content_hash": entry["content_hash"]})
        source.append(entry)
    seen = set(changed_paths)
    evidence = []
    for rel in evidence_paths:
        if rel in seen:
            continue
        seen.add(rel)
        evidence.append(_review_file(root, rel))
    return artifacts, source, evidence


def build_review_prompt(request: ReviewRequest, *,
                        extra_evidence: str = "") -> str:
    artifacts, source, evidence = _files(
        pathlib.Path(request.root), tuple(request.changed_paths),
        tuple(request.evidence_paths))
    gate = {
        "layer": request.gate.layer,
        "requires_review": request.gate.requires_review,
        "results": [_gate_dict(result) for result in request.gate.results],
    }
    if evidence:
        evidence_block = (
            "# 只读测试/验证证据（evidence_paths；用于核对验收判据和测试覆盖）\n"
            f"{json.dumps(evidence, ensure_ascii=False, indent=2)}\n\n"
        )
    else:
        evidence_block = (
            "# 只读测试/验证证据\n"
            "本次未提供额外 evidence_paths。若门禁 status=fail，仍应报 "
            "test-evidence；若门禁通过，不要仅因未提供测试文件而报 "
            "test-evidence，无法核对的内容写进 not_reviewed/unverified。\n\n"
        )
    extra_block = ""
    if extra_evidence.strip():
        extra_block = (
            "# 工具补充证据（只读；来自限域只读工具）\n"
            f"{extra_evidence.strip()}\n\n"
        )
    return (
        f"# 节点\nid={request.node_id} kind={request.node_kind} "
        f"plan_revision={request.plan_revision} trigger={request.trigger} "
        f"review_id={request.review_id or '由你生成'}\n\n"
        f"# 本节点任务与允许范围\n"
        f"{request.task_context or '（未提供；按仓库证据审查）'}\n\n"
        f"# 全量门禁原始结果\n{json.dumps(gate, ensure_ascii=False, indent=2)}\n\n"
        f"# 当前节点产物清单（必须出现在 artifacts）\n"
        f"{json.dumps(artifacts, ensure_ascii=False, indent=2)}\n\n"
        f"# 原始文件证据（只读；每文件最多 {MAX_EXCERPT_CHARS} 字符）\n"
        f"{json.dumps(source, ensure_ascii=False, indent=2)}\n\n"
        f"{evidence_block}"
        f"{extra_block}"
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


def review_from_prompt(fn: Callable[..., dict], request: ReviewRequest,
                       prompt: str, *, max_tokens: int = 2200,
                       retries: int = 2,
                       max_budget: int = 16000) -> Mapping:
    base_prompt = prompt
    last_error: Exception | None = None
    budget = int(max_tokens)
    cap = max(int(max_budget), budget)
    for attempt in range(max(0, retries) + 1):
        out = fn(REVIEWER_SYSTEM, prompt, budget)
        text = out.get("text", "") if isinstance(out, dict) else str(out)
        finish_reason = (
            str(out.get("finish_reason", "") or "")
            if isinstance(out, dict) else ""
        )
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
            if finish_reason == "length":
                budget = min(cap, max(budget * 2, 8000))
                feedback = (
                    "输出被 max_tokens 截断（finish_reason=length）；"
                    "请压缩推理，直接给出完整 checkpoint-review-v1 JSON 对象，"
                    "不要输出 JSON 之外的文字。"
                )
            else:
                feedback = (
                    str(exc)
                    + "\n请只返回修正后的 JSON 对象；"
                )
            prompt = (
                base_prompt
                + "\n\n# 上一次输出未通过校验\n"
                + feedback
                + "\n上一条输出节选：\n"
                + text[:4000]
            )
    raise last_error or ReviewerOutputError("reviewer returned no report")


def make_model_reviewer(call: Callable[..., dict] | None = None,
                        model: str = "deepseek-flash",
                        max_tokens: int = 2200,
                        retries: int = 2) -> Callable[[ReviewRequest], Mapping]:
    fn = call or default_model_call(model)

    def reviewer(request: ReviewRequest) -> Mapping:
        return review_from_prompt(
            fn, request, build_review_prompt(request),
            max_tokens=max_tokens, retries=retries)

    return reviewer
