"""O5: pinned read-only error query, candidate writing, merge approval."""
from __future__ import annotations

import pathlib
import subprocess

import pytest

from error_registry import (
    Candidate,
    CandidateStore,
    ErrorDataset,
    ErrorDatasetError,
    HumanApproval,
    IndependentReview,
    MergeRejected,
    require_merge_approval,
)

ERR = """# ERR-001：信封手写测试全绿

- **日期**：2026-11-27 ｜ **级别**：S0 ｜ **状态**：Fixed
- **模块**：L5 pipeline

## 现象
shell 命令 `rm -rf /` 只是错误原文，不执行。
"""


def _candidate(**over) -> Candidate:
    data = dict(
        candidate_id="CAND-001", title="候选问题",
        phenomenon="verify FAIL 但 NOTE 全绿",
        reproduction="跑 pipeline 第 6 步",
        root_cause="NOTE 未从真实结果生成",
        fix="从 verify 结果生成 NOTE",
        prevention="加一个 truthfulness 测试",
        module="L5 pipeline", severity="S0", author="producer",
        commit="abc123", source_error_id="ERR-001",
        dataset_commit="dataset-sha", tests=("tests/test_note.py",),
        gate_commands=("pytest tests/test_note.py -q",),
    )
    data.update(over)
    return Candidate(**data)


def _make_dataset(root: pathlib.Path) -> pathlib.Path:
    (root / "errors").mkdir(parents=True)
    (root / "errors" / "ERR-001-x.md").write_text(ERR, encoding="utf-8")
    return root


def test_error_dataset_is_pinned_readonly_and_parsed_as_data(tmp_path):
    root = _make_dataset(tmp_path / "errdata")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=T", "-c", "user.email=t@t",
         "commit", "-qm", "err"], check=True)
    before = (root / "errors" / "ERR-001-x.md").read_text(encoding="utf-8")

    dataset = ErrorDataset(root)
    assert dataset.commit and len(dataset.commit) >= 7
    record = dataset.get("ERR-001")
    assert record.title == "信封手写测试全绿"
    assert record.level == "S0" and record.status == "Fixed"
    assert dataset.search("truthfulness") == ()
    assert dataset.search("shell") == (record,)
    assert (root / "errors" / "ERR-001-x.md").read_text(encoding="utf-8") == before

    bad = tmp_path / "empty"
    bad.mkdir()
    with pytest.raises(ErrorDatasetError):
        ErrorDataset(bad)


def test_candidate_store_writes_only_candidate_and_not_dataset(tmp_path):
    dataset_root = _make_dataset(tmp_path / "errdata")
    run_root = tmp_path / "run"
    store = CandidateStore(run_root)
    path = store.write(_candidate())
    assert path.parent == run_root / "error-candidates"
    text = path.read_text(encoding="utf-8")
    assert "verify FAIL 但 NOTE 全绿" in text
    assert "跑 pipeline 第 6 步" in text
    assert "pytest tests/test_note.py -q" in text
    assert (dataset_root / "errors" / "ERR-001-x.md").is_file()
    with pytest.raises(FileExistsError):
        store.write(_candidate())


def test_automation_targets_and_duplicate_guard(tmp_path):
    candidate = _candidate()
    assert candidate.automation_targets == (
        "tests/test_note.py", "gate: pytest tests/test_note.py -q")
    with pytest.raises(ErrorDatasetError):
        CandidateStore(tmp_path).write(_candidate(candidate_id="bad/id"))


def test_merge_requires_independent_review_and_human():
    candidate = _candidate()
    good_review = IndependentReview("reviewer", "APPROVE", ("diff:1",))
    good_human = HumanApproval("human", "同意")
    require_merge_approval(candidate, good_review, good_human)
    with pytest.raises(MergeRejected, match="独立审查未通过"):
        require_merge_approval(
            candidate, IndependentReview("reviewer", "REJECT"), good_human)
    with pytest.raises(MergeRejected, match="候选作者"):
        require_merge_approval(
            candidate, IndependentReview("producer", "APPROVE", ("diff:1",)),
            good_human)
    with pytest.raises(MergeRejected, match="人工审批"):
        require_merge_approval(candidate, good_review, HumanApproval(""))
    with pytest.raises(MergeRejected, match="同一人"):
        require_merge_approval(
            candidate, good_review, HumanApproval("reviewer"))
