"""Bridge between the own runner and the retained T7 context stack.

The bridge owns no protocol logic: it stores observations in T7
``ContextArchive``, renders budget/pressure-limited windows, persists the
archive via the caller, and can invoke T7 ``historian`` to compact older
entries.  T15 owns persistence and (through the injected call) cost recording.
"""
from __future__ import annotations

import re
import time
from typing import Any, Callable

from workflow import context as t7_context
from workflow import historian as t7_historian
from workflow import pressure as t7_pressure

DEFAULT_CONTEXT_BUDGET = 32000
DEFAULT_HISTORIAN_MIN_ENTRIES = 8
DEFAULT_HISTORIAN_KEEP_ENTRIES = 2

_POINTER_RE = re.compile(r"^§([EC])\d+§$")


class ContextBridge:
    """Small stateful adapter around T7 context pieces for one execution."""

    def __init__(
        self,
        archive: t7_context.ContextArchive | None = None,
        *,
        context_window: int | None = None,
        context_budget: int = DEFAULT_CONTEXT_BUDGET,
        pressure_policy: t7_pressure.PressurePolicy | None = None,
        historian_call: Callable[..., dict] | None = None,
        historian_min_entries: int = DEFAULT_HISTORIAN_MIN_ENTRIES,
        historian_keep_entries: int = DEFAULT_HISTORIAN_KEEP_ENTRIES,
        protected_tokens: int | None = None,
        now_ms: Callable[[], int] | None = None,
    ) -> None:
        self.policy = pressure_policy or t7_pressure.DEFAULT_POLICY
        if archive is None:
            if protected_tokens is None:
                protected_tokens = (
                    t7_pressure.protection_window_tokens(
                        context_window, self.policy)
                    or t7_context.DEFAULT_PROTECTED_TOKENS
                )
            archive = t7_context.ContextArchive(
                protected_tokens=max(0, int(protected_tokens)))
        self.archive = archive
        self.context_window = context_window
        self.context_budget = max(0, int(context_budget))
        self.historian_call = historian_call
        self.historian_min_entries = max(1, int(historian_min_entries))
        self.historian_keep_entries = max(0, int(historian_keep_entries))
        self._now_ms = now_ms or (lambda: int(time.time() * 1000))
        self._target_entry: dict[str, int] = {}
        self._expanded: set[int] = set()
        self._forced: set[int] = set()
        self._forced_compartments: set[str] = set()
        self._historian_failed = False
        # A persisted archive may carry live entries from previous steps.
        for entry in self.archive.entries():
            if entry.state == "live":
                self._expanded.add(entry.id)
                if entry.key:
                    self._target_entry[entry.key] = entry.id
        self.last_tokens_in: int | None = None
        self.pressure_bands: list[str] = []
        self.pressure_percent: list[float] = []
        self.omitted_history: list[list[str]] = []
        self.reclaimed: list[int] = []
        self.historian_runs: list[dict[str, Any]] = []

    # ── observations / pointers ────────────────────────────────

    @staticmethod
    def is_pointer(token: str) -> bool:
        return bool(_POINTER_RE.match(str(token).strip()))

    def observe(self, target: str, source: str | None,
                meta: dict[str, Any] | None = None) -> dict[str, Any]:
        info = dict(meta or {})
        if source is None:
            return info
        previous = self._target_entry.get(target)
        eid: int | None = None
        if previous is not None:
            try:
                entry = self.archive.entry(previous)
            except KeyError:
                entry = None
            if entry is not None and entry.raw == source and entry.state == "live":
                eid = previous
        if eid is None:
            eid = self.archive.add(
                "observation", source, importance=0, key=target)
            if previous is not None:
                self._expanded.discard(previous)
        self._target_entry[target] = eid
        self._expanded.add(eid)
        levels = t7_context.observation_levels(self.archive.pointer(eid), source)
        info.setdefault("tag", levels.pointer)
        info.setdefault("summary", levels.summary)
        return info

    def expand_pointer(self, token: str) -> bool:
        raw = str(token).strip()
        match = _POINTER_RE.match(raw)
        if match is None:
            return False
        kind = match.group(1)
        try:
            if kind == "E":
                eid = self.archive.resolve_entry(raw)
                self._expanded.add(eid)
                self._forced.add(eid)
            else:
                self.archive.expand(raw)
                self._forced_compartments.add(raw)
        except (KeyError, ValueError):
            return False
        return True

    # ── pressure / retention / historian ───────────────────────

    def record_usage(self, tokens_in: int | None) -> None:
        self.last_tokens_in = int(tokens_in) if tokens_in else None

    def apply_retention(self, signals) -> None:
        if signals is not None:
            self.archive.apply_signals(signals)

    def pressure_reading(self) -> t7_pressure.PressureReading:
        return t7_pressure.pressure(
            self.last_tokens_in, self.context_window, self.policy)

    def maybe_compact(self, reading=None) -> dict[str, Any] | None:
        if self.historian_call is None or self._historian_failed:
            return None
        reading = reading or self.pressure_reading()
        live = [
            entry for entry in self.archive.entries()
            if entry.state == "live" and not entry.pinned
        ]
        if len(live) <= self.historian_keep_entries:
            return None
        triggered = (
            len(live) >= self.historian_min_entries
            or reading.band in ("execute", "force")
        )
        if not triggered:
            return None
        if self.historian_keep_entries:
            candidates = [
                entry for entry in live[:-self.historian_keep_entries]
                if entry.id not in self._forced
            ]
        else:
            candidates = [
                entry for entry in live if entry.id not in self._forced
            ]
        if not candidates:
            return None
        run = t7_historian.compact_with_historian(
            self.archive, [entry.id for entry in candidates],
            self.historian_call, created=self._now_ms(),
        )
        record = {
            "ok": run.ok,
            "compartment_id": run.compartment_id,
            "attempts": run.attempts,
            "tokens_in": run.tokens_in,
            "tokens_out": run.tokens_out,
            "reason": run.reason,
            "covered": [entry.id for entry in candidates],
        }
        self.historian_runs.append(record)
        if run.ok:
            for entry in candidates:
                self._expanded.discard(entry.id)
        else:
            # Do not keep paying for a failing compaction inside one step.
            self._historian_failed = True
        return record

    # ── per-turn rendering ─────────────────────────────────────

    def begin_turn(self) -> dict[str, Any]:
        reading = self.pressure_reading()
        self.pressure_bands.append(reading.band)
        self.pressure_percent.append(reading.percent)
        budget = self.context_budget
        if reading.band == "execute":
            budget = max(0, budget // 2)
        elif reading.band == "force":
            budget = 0
        if reading.band in ("execute", "force"):
            dropped = self.archive.land_reclaim(
                protected_count=self.policy.protected_count)
            if reading.band == "force":
                live_expanded = [
                    eid for eid in sorted(self._expanded)
                    if self.archive.entry(eid).state == "live"
                ]
                dropped.extend(self.archive.drop(
                    live_expanded, protect=True,
                    protected_count=self.policy.protected_count,
                ))
            for eid in dropped:
                if eid not in self.reclaimed:
                    self.reclaimed.append(eid)

        self.maybe_compact(reading)
        selected = self.archive.select_window(
            self._expanded | self._forced,
            budget_tokens=budget,
            force_ids=sorted(self._forced),
            protected_count=1,
        )
        entries = []
        used = 0
        for eid in selected.included:
            entry = self.archive.entry(eid)
            entries.append({
                "tag": self.archive.pointer(eid),
                "path": entry.key,
                "text": entry.raw,
            })
            used += entry.tokens
        remaining = max(0, budget - used)
        baseline = t7_context.render_baseline(
            self.archive.compartments(),
            budget_tokens=remaining,
            now=self._now_ms(),
        )
        expansions = []
        for ref in sorted(self._forced_compartments):
            try:
                expansions.append({
                    "tag": ref,
                    "text": self.archive.expand(ref),
                })
            except (KeyError, ValueError):
                continue
        omitted = [
            self.archive.pointer(eid) for eid in selected.omitted
        ]
        self.archive.replace_reclaim_queue(selected.omitted)
        self.omitted_history.append(list(omitted))
        payload: dict[str, Any] = {
            "pressure": {
                "band": reading.band,
                "percent": reading.percent,
                "window": reading.window,
            },
        }
        if entries:
            payload["entries"] = entries
        if baseline.text:
            payload["compartments"] = baseline.text
        if expansions:
            payload["compartment_expansions"] = expansions
        if omitted:
            payload["omitted"] = omitted
        return payload

    def summary(self) -> dict[str, Any]:
        return {
            "entries": len(self.archive.entries()),
            "compartments": len(self.archive.compartments()),
            "historian_runs": len(self.historian_runs),
            "pressure_bands": list(self.pressure_bands),
        }
