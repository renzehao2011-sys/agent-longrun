"""Append-only model-call cost ledger for a T15 run."""
from __future__ import annotations

import json
import pathlib
import time
from collections import defaultdict
from datetime import datetime
from typing import Callable


COST_FILE = "cost.jsonl"


class CostLedger:
    def __init__(self, root: str | pathlib.Path,
                 filename: str = COST_FILE) -> None:
        self.root = pathlib.Path(root)
        self.path = self.root / filename

    def record(self, component: str, model: str, result: dict | None,
               elapsed_ms: float, *, ok: bool = True,
               error: str = "") -> None:
        result = result if isinstance(result, dict) else {}
        entry = {
            "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
            "component": component,
            "model": model,
            "tokens_in": int(result.get("tokens_in", 0) or 0),
            "tokens_out": int(result.get("tokens_out", 0) or 0),
            "hit_rate": float(result.get("hit_rate", 0) or 0),
            "cached": bool(result.get("cached", False)),
            "elapsed_ms": round(float(elapsed_ms), 1),
            "ok": ok,
            "error": error,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            handle.flush()

    def entries(self) -> list[dict]:
        if not self.path.is_file():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                out.append(item)
        return out

    def total_tokens_out(self) -> int:
        return sum(int(item.get("tokens_out", 0) or 0)
                   for item in self.entries())

    def summary(self) -> dict:
        components: dict[str, dict] = defaultdict(
            lambda: {"calls": 0, "tokens_in": 0, "tokens_out": 0,
                     "elapsed_ms": 0.0, "errors": 0})
        total = {"calls": 0, "tokens_in": 0, "tokens_out": 0,
                 "elapsed_ms": 0.0, "errors": 0}
        for item in self.entries():
            key = str(item.get("component", "unknown"))
            component = components[key]
            for target in (component, total):
                target["calls"] += 1
                target["tokens_in"] += int(item.get("tokens_in", 0) or 0)
                target["tokens_out"] += int(item.get("tokens_out", 0) or 0)
                target["elapsed_ms"] += float(item.get("elapsed_ms", 0) or 0)
                target["errors"] += 0 if item.get("ok", True) else 1
        for value in (*components.values(), total):
            value["elapsed_ms"] = round(value["elapsed_ms"], 1)
        return {"total": total, "by_component": dict(components)}


def tracked_call(base: Callable[..., dict], ledger: CostLedger,
                 component: str, model: str) -> Callable[..., dict]:
    def call(system, user, budget):
        started = time.perf_counter()
        try:
            result = base(system, user, budget)
        except Exception as exc:
            ledger.record(
                component, model, {}, (time.perf_counter() - started) * 1000,
                ok=False, error=type(exc).__name__,
            )
            raise
        ledger.record(
            component, model, result, (time.perf_counter() - started) * 1000)
        return result

    return call
