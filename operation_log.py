"""Bilingual human-readable operation log for T15 runs.

Every operation is appended once with a timestamp, a Chinese description and
the same English description. Callers can add a bilingual rollback hint.
The file is append-only so earlier evidence is never rewritten.
"""
from __future__ import annotations

import os
import pathlib
from datetime import datetime


class OperationLog:
    def __init__(self, root: str | pathlib.Path,
                 filename: str = "run.log.md") -> None:
        self.root = pathlib.Path(root)
        self.path = self.root / filename
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(
                "# T15 运行日志 / T15 Run Log\n\n"
                "> 每个操作记录时间、中文说明、English description 与回滚提示。\n"
                "> Every operation records a timestamp, a Chinese description, "
                "an English description, and a rollback hint.\n",
                encoding="utf-8",
            )

    def record(self, operation: str, *, zh: str, en: str,
               rollback_zh: str = "", rollback_en: str = "") -> None:
        if not operation.strip() or not zh.strip() or not en.strip():
            raise ValueError("operation/zh/en 不能为空")
        when = datetime.now().astimezone().isoformat(timespec="seconds")
        lines = [
            f"\n## {when} · {operation}",
            "",
            f"**中文**：{zh}",
            "",
            f"**English**: {en}",
        ]
        if rollback_zh.strip() or rollback_en.strip():
            lines.extend([
                "",
                f"**回滚提示（中文）**：{rollback_zh}",
                "",
                f"**Rollback (English)**: {rollback_en}",
            ])
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
