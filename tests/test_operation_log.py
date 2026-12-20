"""Human-readable bilingual operation log and plan rollback snapshots."""
from __future__ import annotations

import re

from operation_log import OperationLog


def test_operation_log_is_append_only_and_bilingual(tmp_path):
    log = OperationLog(tmp_path)
    log.record(
        "step.start",
        zh="开始执行任务 T1。",
        en="Started task T1.",
        rollback_zh="恢复 plan。",
        rollback_en="Restore the plan.",
    )
    log.record("step.done", zh="任务 T1 完成。", en="Task T1 completed.")
    text = (tmp_path / "run.log.md").read_text(encoding="utf-8")
    assert "T15 运行日志 / T15 Run Log" in text
    assert "开始执行任务 T1。" in text and "Started task T1." in text
    assert "任务 T1 完成。" in text and "Task T1 completed." in text
    assert "**回滚提示（中文）**：恢复 plan。" in text
    assert "**Rollback (English)**: Restore the plan." in text
    assert len(re.findall(r"^## .+ · ", text, re.M)) == 2
