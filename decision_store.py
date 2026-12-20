"""File persistence for DecisionQueue, step counts, and artifact paths."""
from __future__ import annotations

import json
import os
import pathlib
import tempfile
from dataclasses import dataclass
from typing import Any

from decision_gate import DecisionQueue


@dataclass(frozen=True)
class DecisionState:
    queue: DecisionQueue
    steps: int = 0
    artifacts: tuple[str, ...] = ()
    tokens: int = 0
    started_at: float = 0.0
    progress_steps: int = 0
    progress_artifacts: int = 0


class DecisionStore:
    def __init__(self, root: str | pathlib.Path,
                 filename: str = "decisions.json") -> None:
        self.root = pathlib.Path(root)
        self.path = self.root / filename

    def exists(self) -> bool:
        return self.path.is_file()

    def save(self, queue: DecisionQueue, *, steps: int = 0,
             artifacts: tuple[str, ...] = (), tokens: int = 0,
             started_at: float = 0.0, progress_steps: int = 0,
             progress_artifacts: int = 0) -> None:
        payload = {
            "version": 1,
            "decisions": queue.to_dict(),
            "steps": int(steps),
            "artifacts": list(artifacts),
            "tokens": int(tokens),
            "started_at": float(started_at),
            "progress_steps": int(progress_steps),
            "progress_artifacts": int(progress_artifacts),
        }
        self.root.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            prefix=".decisions.", suffix=".tmp", dir=str(self.root), text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
        except Exception:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass
            raise

    def load(self) -> DecisionState:
        if not self.exists():
            return DecisionState(DecisionQueue())
        payload: Any = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError("unsupported decisions.json version")
        return DecisionState(
            queue=DecisionQueue.from_dict(payload.get("decisions", [])),
            steps=int(payload.get("steps", 0)),
            artifacts=tuple(payload.get("artifacts", ())),
            tokens=int(payload.get("tokens", 0)),
            started_at=float(payload.get("started_at", 0.0)),
            progress_steps=int(payload.get("progress_steps", 0)),
            progress_artifacts=int(payload.get("progress_artifacts", 0)),
        )
