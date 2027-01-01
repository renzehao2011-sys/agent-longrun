"""Tool-using read-only checkpoint reviewer adapter.

The model can request bounded read-only tools (list/read/search and a pytest
check in an isolated copy of the review root) before emitting the final
checkpoint-review-v1 JSON. The final report is still validated by
checkpoint_review.validate_review_report (fail-closed).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Callable, Mapping

from checkpoint_review import (
    ReviewRequest,
    ReviewValidationError,
    validate_review_report,
)
from reviewer_adapter import (
    MAX_EXCERPT_CHARS,
    REVIEWER_SYSTEM,
    ReviewerOutputError,
    _json_object,
    build_review_prompt,
    default_model_call,
    review_from_prompt,
)

TOOL_CALL_RE = re.compile(
    r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)
FENCE_TOOL_RE = re.compile(
    r"```json\s*\n\s*(\{\s*\"(?:name|tool)\".*?\})\s*```", re.S)

_FINAL_ONLY_RULE = "只输出一个 JSON 对象，不要 Markdown、解释或代码块外文字。"
TOOL_REVIEWER_SYSTEM = REVIEWER_SYSTEM.replace(
    _FINAL_ONLY_RULE,
    "需要更多证据时，只输出一个或多个 <tool_call>{...}</tool_call>；"
    "证据足够后只输出一个最终 checkpoint-review-v1 JSON 对象，"
    "不要输出其他解释或 Markdown。",
) + (
    "\n你可以使用以下只读工具补充证据（不能改文件、不能提交、"
    "不能运行任意 shell）：\n"
    "- list_files(path='.', recursive=false)：列出目录/文件；\n"
    "- read_file(path, start_line=1, limit=200)：按行读取文本文件；\n"
    "- search(pattern, path='.', max_results=20)：正则搜索文本文件；\n"
    "- run_check(test='tests/test_a.py')：在隔离副本里运行 pytest，"
    "不会修改原目录。\n"
    "工具调用格式：<tool_call>{\"name\":\"read_file\","
    "\"arguments\":{\"path\":\"src/a.py\"}}</tool_call>\n"
    "收到工具结果后再决定继续调用或输出最终 JSON；"
    "未实际拿到的证据要写进 unverified/not_reviewed。\n"
    "同一个实现缺陷只保留一条主 finding，默认归为 correctness；"
    "没有独立于该缺陷的需求缺失/冲突时，不要为同一个点重复追加"
    " requirement/claim。\n"
    "使用工具补充证据后，仍要逐项检查同模块与本次改动共享口径的未改函数/"
    "docstring/旧测试；工具结果不会降低范围内 minor 的报告要求。"
)

TOOL_GUIDE = (
    "你可以按需调用只读工具补充证据；需要证据时只输出 <tool_call> JSON，"
    "证据足够后只输出最终 checkpoint-review-v1 JSON，二者不要混在同一轮。\n"
    "可用工具：list_files(path='.', recursive=false)、"
    "read_file(path, start_line=1, limit=200)、"
    "search(pattern, path='.', max_results=20)、"
    "run_check(test='tests/test_a.py')。\n"
    "工具结果会随后返回；不要假装看过未读取的内容。"
)

class ToolReviewerError(ReviewerOutputError):
    """Tool reviewer exceeded bounds or failed to produce a valid report."""


class ToolError(ValueError):
    """A requested read-only tool operation is invalid or denied."""


def _parse_int(value: Any, default: int) -> int:
    try:
        if value is None or value == "":
            return default
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ToolError("参数必须是整数") from exc


class ReadOnlyToolbox:
    """Bounded read-only file tools rooted at the review request root."""

    IGNORE_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv",
                   "node_modules"}

    def __init__(self, root: str | pathlib.Path, *,
                 max_file_bytes: int = 2_000_000,
                 max_read_lines: int = 200,
                 max_search_results: int = 20,
                 max_result_chars: int = 20_000,
                 check_timeout_s: int = 120) -> None:
        self.root = pathlib.Path(root).resolve()
        self.max_file_bytes = max_file_bytes
        self.max_read_lines = max_read_lines
        self.max_search_results = max_search_results
        self.max_result_chars = max_result_chars
        self.check_timeout_s = check_timeout_s

    def _path(self, rel: Any) -> pathlib.Path:
        if not isinstance(rel, str) or not rel.strip():
            raise ToolError("path 必须是非空相对路径")
        candidate = pathlib.Path(rel)
        if candidate.is_absolute():
            raise ToolError("不允许绝对路径")
        try:
            target = (self.root / candidate).resolve()
            target.relative_to(self.root)
        except (OSError, ValueError) as exc:
            raise ToolError("路径越过审查根目录") from exc
        return target

    def _rel(self, target: pathlib.Path) -> str:
        return target.relative_to(self.root).as_posix()

    def _read_text(self, target: pathlib.Path) -> str:
        if not target.is_file():
            raise ToolError(f"文件不存在：{self._rel(target)}")
        if target.stat().st_size > self.max_file_bytes:
            raise ToolError(
                f"文件超过 {self.max_file_bytes} 字节，请用 search 或分段读取")
        raw = target.read_bytes()
        if b"\x00" in raw:
            raise ToolError("二进制文件不支持 read_file")
        return raw.decode("utf-8", errors="replace")

    def list_files(self, path: str = ".", recursive: bool = False,
                   limit: int = 200) -> dict:
        target = self._path(path)
        if not target.exists():
            raise ToolError(f"路径不存在：{path}")
        limit = max(1, min(_parse_int(limit, 200), 500))
        entries: list[dict] = []
        truncated = False
        if target.is_file():
            entries.append({"path": self._rel(target), "type": "file"})
        elif recursive:
            for dirpath, dirnames, filenames in os.walk(target):
                dirnames[:] = [name for name in sorted(dirnames)
                               if name not in self.IGNORE_DIRS]
                for name in sorted(filenames):
                    p = pathlib.Path(dirpath) / name
                    if len(entries) >= limit:
                        truncated = True
                        break
                    entries.append({"path": self._rel(p), "type": "file"})
                if truncated:
                    break
        else:
            children = sorted(target.iterdir())
            for child in children:
                if child.name in self.IGNORE_DIRS:
                    continue
                if len(entries) >= limit:
                    truncated = True
                    break
                entries.append({
                    "path": self._rel(child),
                    "type": "dir" if child.is_dir() else "file",
                })
        return {"path": path, "entries": entries, "truncated": truncated}

    def read_file(self, path: str, start_line: int = 1,
                  limit: int = 200) -> dict:
        target = self._path(path)
        text = self._read_text(target)
        lines = text.splitlines()
        total = len(lines)
        start = max(1, _parse_int(start_line, 1))
        count = max(1, min(_parse_int(limit, 200), self.max_read_lines))
        end = min(total, start - 1 + count)
        body = "\n".join(
            f"{number}: {lines[number - 1]}"
            for number in range(start, end + 1)
        )
        if len(body) > self.max_result_chars:
            body = body[:self.max_result_chars] + "\n…（结果截断）"
        return {
            "path": self._rel(target),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "total_lines": total,
            "start_line": start,
            "end_line": end,
            "content": body,
            "truncated": end < total,
        }

    def search(self, pattern: str, path: str = ".",
               max_results: int = 20) -> dict:
        if not isinstance(pattern, str) or not pattern:
            raise ToolError("pattern 必须是非空字符串")
        try:
            regex = re.compile(pattern)
        except re.error as exc:
            raise ToolError(f"正则表达式无效：{exc}") from exc
        target = self._path(path)
        if not target.exists():
            raise ToolError(f"路径不存在：{path}")
        want = max(1, min(_parse_int(max_results, 20),
                          self.max_search_results))
        files = [target] if target.is_file() else []
        if target.is_dir():
            for dirpath, dirnames, filenames in os.walk(target):
                dirnames[:] = [name for name in sorted(dirnames)
                               if name not in self.IGNORE_DIRS]
                files.extend(pathlib.Path(dirpath) / name
                             for name in sorted(filenames))
        matches = []
        truncated = False
        for file_path in files:
            try:
                if file_path.stat().st_size > self.max_file_bytes:
                    continue
                raw = file_path.read_bytes()
                if b"\x00" in raw:
                    continue
                text = raw.decode("utf-8", errors="replace")
            except OSError:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                if regex.search(line):
                    matches.append({
                        "path": self._rel(file_path),
                        "line": lineno,
                        "text": line.strip()[:240],
                    })
                    if len(matches) >= want:
                        truncated = True
                        break
            if truncated:
                break
        return {"pattern": pattern, "matches": matches,
                "truncated": truncated}

    def run_check(self, test: str, timeout_s: int | None = None,
                  limit: int = 200) -> dict:
        if not isinstance(test, str) or not test.strip():
            raise ToolError("test 必须是非空测试路径")
        if test.startswith("-"):
            raise ToolError("test 不能是命令行选项")
        file_part = test.split("::", 1)[0]
        target = self._path(file_part)
        if not target.is_file():
            raise ToolError(f"测试文件不存在：{file_part}")
        timeout = max(1, min(
            _parse_int(timeout_s, self.check_timeout_s),
            self.check_timeout_s))
        with tempfile.TemporaryDirectory(prefix="t15-tool-review-") as tmp:
            copy_root = pathlib.Path(tmp) / "root"
            ignore = shutil.ignore_patterns(
                ".git", "__pycache__", ".pytest_cache", "*.pyc", ".venv",
                "node_modules")
            shutil.copytree(self.root, copy_root, ignore=ignore)
            env = dict(os.environ)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            try:
                completed = subprocess.run(
                    [sys.executable, "-m", "pytest", test, "-q",
                     "--no-header", "-p", "no:cacheprovider"],
                    cwd=copy_root, env=env, capture_output=True, text=True,
                    timeout=timeout,
                )
            except subprocess.TimeoutExpired:
                return {"test": test, "passed": False, "timeout": True,
                        "stdout_tail": "", "stderr_tail": f"timeout {timeout}s"}
        return {
            "test": test,
            "passed": completed.returncode == 0,
            "exit_code": completed.returncode,
            "stdout_tail": (completed.stdout or "")[-2000:],
            "stderr_tail": (completed.stderr or "")[-1000:],
        }

    def execute(self, name: str, arguments: Mapping[str, Any] | None) -> dict:
        args = dict(arguments or {})
        methods = {
            "list_files": self.list_files,
            "read_file": self.read_file,
            "search": self.search,
            "run_check": self.run_check,
        }
        method = methods.get(str(name))
        if method is None:
            return {"error": f"unknown tool: {name}"}
        try:
            return method(**args)
        except ToolError as exc:
            return {"error": str(exc)}
        except (OSError, ValueError, TypeError) as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}


def parse_tool_calls(text: str) -> tuple[list[dict], list[str]]:
    if not isinstance(text, str):
        return [], ["工具调用必须是文本"]
    calls: list[dict] = []
    errors: list[str] = []
    for pattern in (TOOL_CALL_RE, FENCE_TOOL_RE):
        for match in pattern.finditer(text):
            try:
                obj = json.loads(match.group(1))
            except json.JSONDecodeError as exc:
                errors.append(f"工具调用 JSON 无效：{exc.msg}")
                continue
            if not isinstance(obj, dict):
                errors.append("工具调用必须是 JSON 对象")
                continue
            name = obj.get("name") or obj.get("tool") or ""
            if not isinstance(name, str) or not name:
                errors.append("工具调用缺少 name")
                continue
            arguments = obj.get("arguments") or obj.get("args") or {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    errors.append(f"{name} 的 arguments 不是合法 JSON")
                    arguments = {}
            if not isinstance(arguments, dict):
                errors.append(f"{name} 的 arguments 必须是对象")
                arguments = {}
            call = {"name": name, "arguments": arguments}
            if call not in calls:
                calls.append(call)
    return calls, errors


def _existing_under(root: pathlib.Path, rel: str) -> pathlib.Path | None:
    try:
        candidate = pathlib.Path(rel)
        if candidate.is_absolute():
            return None
        target = (root / candidate).resolve()
        target.relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return target


def needs_tool_evidence(request: ReviewRequest) -> bool:
    """Whether prompt-only evidence misses files or truncated content."""
    if tuple(getattr(request, "context_paths", ()) or ()):
        return True
    root = pathlib.Path(request.root).resolve()
    known = set(request.changed_paths) | set(request.evidence_paths)
    for rel in (*request.changed_paths, *request.evidence_paths):
        target = _existing_under(root, rel)
        if target is None or not target.is_file():
            continue
        try:
            raw = target.read_bytes()
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8", errors="replace")
        except OSError:
            continue
        if len(text) > MAX_EXCERPT_CHARS:
            return True
    for rel in re.findall(r"[\w./-]+\.py", request.task_context or ""):
        if rel in known:
            continue
        target = _existing_under(root, rel)
        if target is not None and target.is_file():
            return True
    return False


def _tool_prompt(base_prompt: str, transcript: list[str], *,
                 initial: bool = False) -> str:
    parts = [base_prompt, "# 只读工具\n" + TOOL_GUIDE]
    if transcript:
        parts.append("# 已有工具/校验记录\n" + "\n\n".join(transcript))
        parts.append(
            "请基于以上工具记录继续：需要更多证据就继续输出 <tool_call>；"
            "否则只输出最终 checkpoint-review-v1 JSON 对象。")
    elif initial:
        parts.append("证据足够时直接输出最终 JSON；需要更多证据再调用工具。")
    return "\n\n".join(parts)


def collect_requested_evidence(
    request: ReviewRequest,
    *,
    max_evidence_chars: int = 50000,
    per_file_chars: int = 30000,
    tail_keep_chars: int = 10000,
) -> str:
    """Deterministically read context files and post-excerpt tails."""
    root = pathlib.Path(request.root).resolve()
    known = set(request.changed_paths) | set(request.evidence_paths)
    context_rels = list(getattr(request, "context_paths", ()) or ())
    for rel in re.findall(r"[\w./-]+\.py", request.task_context or ""):
        if rel in known or rel in context_rels:
            continue
        target = _existing_under(root, rel)
        if target is not None and target.is_file():
            context_rels.append(rel)

    def numbered(text: str, start: int = 1) -> str:
        return "\n".join(
            f"{start + index}: {line}"
            for index, line in enumerate(text.splitlines())
        )

    def read_text(target: pathlib.Path) -> str | None:
        raw = target.read_bytes()
        if b"\x00" in raw:
            return None
        return raw.decode("utf-8", errors="replace")

    blocks: list[dict] = []
    for rel in dict.fromkeys(context_rels):
        target = _existing_under(root, rel)
        if target is None or not target.is_file():
            continue
        try:
            text = read_text(target)
        except OSError:
            continue
        if text is None:
            continue
        content = numbered(text)
        if len(content) > per_file_chars:
            keep = min(tail_keep_chars, per_file_chars // 3)
            content = (
                content[:per_file_chars - keep]
                + "\n…（中间内容截断）…\n"
                + content[-keep:]
            )
        blocks.append({
            "path": rel,
            "source": "context/reference",
            "reason": "task_context 提到或作为上下文提供，prompt-only reviewer 看不到",
            "content": content,
        })

    seen = set(context_rels)
    for rel in (*request.changed_paths, *request.evidence_paths):
        if rel in seen:
            continue
        seen.add(rel)
        target = _existing_under(root, rel)
        if target is None or not target.is_file():
            continue
        try:
            text = read_text(target)
        except OSError:
            continue
        if text is None or len(text) <= MAX_EXCERPT_CHARS:
            continue
        lines = text.splitlines()
        consumed = 0
        start_index = len(lines)
        for index, line in enumerate(lines):
            if consumed + len(line) + 1 > MAX_EXCERPT_CHARS:
                start_index = index
                break
            consumed += len(line) + 1
        if start_index >= len(lines):
            continue
        start_line = start_index + 1
        content = numbered("\n".join(lines[start_index:]), start_line)
        if len(content) > per_file_chars:
            keep = min(tail_keep_chars, per_file_chars // 3)
            content = (
                content[:per_file_chars - keep]
                + "\n…（中间内容截断）…\n"
                + content[-keep:]
            )
        blocks.append({
            "path": rel,
            "source": "after_excerpt",
            "reason": "文件超过 12000 字符，以下是 prompt 截断之后的内容"
                      "（长文件保留首尾片段）",
            "start_line": start_line,
            "content": content,
        })

    if not blocks:
        return ""
    evidence = json.dumps(blocks, ensure_ascii=False, indent=2)
    if len(evidence) > max_evidence_chars:
        evidence = evidence[:max_evidence_chars] + "\n…（工具补充证据已截断）"
    return evidence


def make_tool_model_reviewer(
    call: Callable[..., dict] | None = None,
    model: str = "deepseek-flash",
    max_tokens: int = 2500,
    max_turns: int = 6,
    max_tool_calls: int = 12,
    max_budget: int = 16000,
    toolbox_kwargs: Mapping[str, Any] | None = None,
) -> Callable[[ReviewRequest], Mapping]:
    fn = call or default_model_call(model)

    def reviewer(request: ReviewRequest) -> Mapping:
        toolbox = ReadOnlyToolbox(request.root, **(toolbox_kwargs or {}))
        base_prompt = build_review_prompt(request)
        transcript: list[str] = []
        prompt = _tool_prompt(base_prompt, transcript, initial=True)
        used = 0
        budget = int(max_tokens)
        cap = max(int(max_budget), budget)
        last_error: Exception | None = None
        for _turn in range(max(1, max_turns)):
            out = fn(TOOL_REVIEWER_SYSTEM, prompt, budget)
            text = out.get("text", "") if isinstance(out, dict) else str(out)
            finish_reason = (
                str(out.get("finish_reason", "") or "")
                if isinstance(out, dict) else ""
            )
            if finish_reason == "length":
                budget = min(cap, max(budget * 2, 8000))
                transcript.append(
                    "上一次输出被 max_tokens 截断（finish_reason=length）；"
                    "请压缩推理或拆分工具调用，最终只给出完整 "
                    "checkpoint-review-v1 JSON 对象。")
                prompt = _tool_prompt(base_prompt, transcript)
                continue
            calls, call_errors = parse_tool_calls(text)
            if calls:
                if used + len(calls) > max_tool_calls:
                    raise ToolReviewerError(
                        f"工具调用超过上限 {max_tool_calls}")
                transcript.append(
                    "助手工具调用：\n" + json.dumps(calls, ensure_ascii=False))
                results = []
                for call_item in calls:
                    used += 1
                    results.append({
                        "name": call_item["name"],
                        "arguments": call_item["arguments"],
                        "result": toolbox.execute(
                            call_item["name"], call_item["arguments"]),
                    })
                transcript.append(
                    "工具结果：\n" + json.dumps(results, ensure_ascii=False))
                if call_errors:
                    transcript.append(
                        "工具调用解析错误：\n" + "\n".join(call_errors))
                prompt = _tool_prompt(base_prompt, transcript)
                continue
            if call_errors:
                transcript.append(
                    "工具调用解析错误：\n" + "\n".join(call_errors)
                    + "\n输出节选：\n" + text[:2000])
                prompt = _tool_prompt(base_prompt, transcript)
                continue
            try:
                report = _json_object(text)
                if request.review_id:
                    report = dict(report)
                    report["review_id"] = request.review_id
                validate_review_report(
                    report, gate_passed=request.gate.passed)
                return report
            except (ReviewerOutputError, ReviewValidationError) as exc:
                last_error = exc
                transcript.append(
                    "上一次输出未通过校验：\n" + str(exc)
                    + "\n输出节选：\n" + text[:2000])
                prompt = _tool_prompt(base_prompt, transcript)
        # The tool phase is bounded. Give the model one final, tool-free
        # attempt to turn the collected evidence into a protocol report.
        transcript.append(
            "工具轮次已用尽；不要再调用工具。请基于上面的原始证据与工具"
            "记录，只输出一个完整的 checkpoint-review-v1 JSON 对象。")
        final_prompt = (
            base_prompt
            + "\n\n# 已有工具/校验记录\n"
            + "\n\n".join(transcript)
            + "\n\n请只输出最终 checkpoint-review-v1 JSON 对象，"
            "不要再调用工具。"
        )
        out = fn(REVIEWER_SYSTEM, final_prompt, budget)
        text = out.get("text", "") if isinstance(out, dict) else str(out)
        try:
            report = _json_object(text)
            if request.review_id:
                report = dict(report)
                report["review_id"] = request.review_id
            validate_review_report(report, gate_passed=request.gate.passed)
            return report
        except (ReviewerOutputError, ReviewValidationError) as exc:
            detail = last_error if last_error is not None else exc
            raise ToolReviewerError(
                f"tool reviewer 在 {max_turns} 轮工具后最终校验失败：{detail}"
            ) from exc

    return reviewer


def make_auto_reviewer(
    call: Callable[..., dict] | None = None,
    model: str = "deepseek-flash",
    max_tokens: int = 2200,
    retries: int = 2,
    evidence_max_chars: int = 40000,
) -> Callable[[ReviewRequest], Mapping]:
    """Prefetch missing evidence deterministically, then judge with the model prompt."""
    fn = call or default_model_call(model)

    def reviewer(request: ReviewRequest) -> Mapping:
        if not needs_tool_evidence(request):
            return review_from_prompt(
                fn, request, build_review_prompt(request),
                max_tokens=max_tokens, retries=retries)
        extra = collect_requested_evidence(
            request, max_evidence_chars=evidence_max_chars)
        if not extra.strip():
            return review_from_prompt(
                fn, request, build_review_prompt(request),
                max_tokens=max_tokens, retries=retries)
        return review_from_prompt(
            fn, request,
            build_review_prompt(request, extra_evidence=extra),
            max_tokens=max_tokens, retries=retries)

    return reviewer
