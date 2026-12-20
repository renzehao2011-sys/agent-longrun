"""O5 error-dataset pin/query, candidate writing, and merge approval gate.

The error-dataset is read-only to T15. Run-time discoveries may only be
written as candidates in the run workspace. Merging back requires both an
independent approval and a human approval; this module exposes that gate but
does not silently modify the authoritative dataset.
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Any

ERROR_ID = re.compile(r"^ERR-\d{3}$")
CANDIDATE_ID = re.compile(r"^[A-Za-z0-9_.-]+$")


class ErrorDatasetError(ValueError):
    """Error dataset missing or invalid."""


class MergeRejected(ValueError):
    """Candidate lacks required independent/human approval."""


@dataclass(frozen=True)
class ErrorRecord:
    id: str
    title: str
    date: str
    level: str
    status: str
    module: str
    path: pathlib.Path
    text: str


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    title: str
    phenomenon: str
    reproduction: str
    root_cause: str
    fix: str
    prevention: str
    module: str = ""
    severity: str = "S1"
    author: str = ""
    commit: str = ""
    source_error_id: str = ""
    dataset_commit: str = ""
    tests: tuple[str, ...] = ()
    gate_commands: tuple[str, ...] = ()
    status: str = "candidate"

    @property
    def automation_targets(self) -> tuple[str, ...]:
        return (*self.tests,
                *(f"gate: {command}" for command in self.gate_commands))


@dataclass(frozen=True)
class IndependentReview:
    reviewer: str
    verdict: str
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class HumanApproval:
    approver: str
    note: str = ""


def find_error_dataset_root() -> pathlib.Path | None:
    candidates = []
    if os.environ.get("ERROR_DATASET_ROOT"):
        candidates.append(pathlib.Path(os.environ["ERROR_DATASET_ROOT"]))
    candidates.extend([
        pathlib.Path("/root/workspace/error-dataset"),
        pathlib.Path(__file__).resolve().parent / "vendor" / "error-dataset",
    ])
    for candidate in candidates:
        if (candidate / "errors").is_dir():
            return candidate
    return None


def _git_commit(root: pathlib.Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=10).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _field(text: str, label: str) -> str:
    # Read metadata as inert text; never eval or execute file content.
    pattern = rf"\*\*{re.escape(label)}\*\*[：:]\s*([^｜|\n]+)"
    match = re.search(pattern, text)
    return match.group(1).strip() if match else ""


def _parse_error(path: pathlib.Path) -> ErrorRecord:
    text = path.read_text(encoding="utf-8")
    first = text.splitlines()[0] if text else ""
    match = re.match(r"^#\s+(ERR-\d+)\s*[：:]?\s*(.*)$", first)
    if not match:
        raise ErrorDatasetError(f"无法解析错误记录标题：{path}")
    return ErrorRecord(
        id=match.group(1),
        title=match.group(2).strip(),
        date=_field(text, "日期"),
        level=_field(text, "级别"),
        status=_field(text, "状态"),
        module=_field(text, "模块"),
        path=path,
        text=text,
    )


class ErrorDataset:
    """Read-only pinned view of an error-dataset checkout."""

    def __init__(self, root: str | pathlib.Path) -> None:
        self.root = pathlib.Path(root)
        errors_dir = self.root / "errors"
        if not errors_dir.is_dir():
            raise ErrorDatasetError(f"缺少 errors/：{errors_dir}")
        self.commit = _git_commit(self.root)
        self.records = tuple(
            _parse_error(path) for path in sorted(errors_dir.glob("ERR-*.md")))

    def get(self, error_id: str) -> ErrorRecord | None:
        return next((record for record in self.records
                     if record.id == error_id), None)

    def search(self, query: str) -> tuple[ErrorRecord, ...]:
        needle = query.lower()
        return tuple(
            record for record in self.records
            if needle in record.title.lower()
            or needle in record.text.lower()
        )


class CandidateStore:
    def __init__(self, root: str | pathlib.Path,
                 directory: str = "error-candidates") -> None:
        self.root = pathlib.Path(root)
        self.directory = self.root / directory

    def write(self, candidate: Candidate) -> pathlib.Path:
        if not CANDIDATE_ID.fullmatch(candidate.candidate_id):
            raise ErrorDatasetError(
                f"candidate_id 不合法：{candidate.candidate_id!r}")
        if not candidate.title.strip() or not candidate.phenomenon.strip():
            raise ErrorDatasetError("candidate 缺 title/phenomenon")
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"{candidate.candidate_id}.md"
        if path.exists():
            raise FileExistsError(f"candidate already exists: {path}")
        with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.directory,
                prefix=path.name + ".", delete=False) as handle:
            handle.write(_render_candidate(candidate))
            tmp = pathlib.Path(handle.name)
        os.replace(tmp, path)
        return path


def _render_candidate(candidate: Candidate) -> str:
    lines = [
        f"# {candidate.candidate_id}：{candidate.title}",
        "",
        f"- **状态**：{candidate.status}",
        f"- **级别**：{candidate.severity}",
        f"- **模块**：{candidate.module}",
        f"- **作者**：{candidate.author}",
        f"- **来源错误**：{candidate.source_error_id}",
        f"- **数据集版本**：{candidate.dataset_commit}",
        "",
        "## 现象", candidate.phenomenon,
        "", "## 复现", candidate.reproduction,
        "", "## 根因", candidate.root_cause,
        "", "## 解决", candidate.fix,
        "", f"commit `{candidate.commit}`",
        "", "## 预防", candidate.prevention,
        "", "## 测试/门禁候选",
    ]
    if candidate.tests:
        lines.extend(f"- 测试：{test}" for test in candidate.tests)
    if candidate.gate_commands:
        lines.extend(f"- 门禁：{command}" for command in candidate.gate_commands)
    if not candidate.automation_targets:
        lines.append("- 无")
    return "\n".join(lines) + "\n"


def require_merge_approval(candidate: Candidate,
                           review: IndependentReview,
                           human: HumanApproval) -> None:
    """Raise unless an independent reviewer and a human both approve."""
    if review.verdict != "APPROVE":
        raise MergeRejected("独立审查未通过")
    if not review.reviewer.strip() or not review.evidence:
        raise MergeRejected("独立审查缺 reviewer/evidence")
    if candidate.author and review.reviewer == candidate.author:
        raise MergeRejected("独立审查不能由候选作者自己完成")
    if not human.approver.strip():
        raise MergeRejected("缺人工审批")
    if human.approver == review.reviewer:
        raise MergeRejected("人工审批不能与独立审查为同一人")
