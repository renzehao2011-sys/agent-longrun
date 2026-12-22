"""Moved T7 context/pressure/historian modules (minimal local dependencies)."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from workflow import claims as C
from workflow import context_policy as CP
from workflow import historian as H
from workflow import pressure as P
from workflow import progress as PR
from workflow import store
from workflow.context import (
    Compartment, ContextArchive, TIERS, estimate_tokens,
    render_baseline, render_compartment,
)


def _comp(cid, created, tiers=None, importance=50):
    tiers = tiers or {t: f"C{cid}-{t}" for t in TIERS}
    return Compartment(id=cid, covered=(cid,), tiers=tiers,
                       importance=importance, created=created)


def test_context_expand_protect_drop_and_compartment():
    a = ContextArchive(protected_tokens=3)
    e1 = a.add("observation", "A" * 8, key="src/a.py")
    e2 = a.add("observation", "B" * 8, key="src/b.py")
    assert a.expand(e1) == "A" * 8
    assert e2 in a.protected_ids() and e1 not in a.protected_ids()
    assert a.drop([e1, e2]) == [e1]
    assert a.expand(e1) == "A" * 8
    cid = a.compact([e1, e2], tiers={t: f"summary-{t}" for t in TIERS},
                    importance=60, created=1)
    transcript = a.expand(f"§C{cid}§")
    assert "A" * 8 in transcript and "B" * 8 in transcript


def test_baseline_prefers_new_and_marks_omitted():
    comps = [_comp(1, 1, tiers={t: "same words" for t in TIERS})]
    comps += [_comp(2, 2, tiers={t: "same words" for t in TIERS}),
              _comp(3, 3, tiers={t: "same words" for t in TIERS})]
    cost = estimate_tokens(render_compartment(comps[0], 0))
    r = render_baseline(comps, budget_tokens=cost * 2, now=0)
    assert r.included == (2, 3) and r.omitted == (1,)
    assert "§C1§" in r.text


def test_pressure_bands_and_protection_window():
    assert P.pressure(64999, 100_000).band == "defer"
    assert P.pressure(65000, 100_000).band == "execute"
    assert P.pressure(85000, 100_000).band == "force"
    assert P.protection_window_tokens(100_000) == 8_000
    assert P.protection_window_tokens(2_000_000) == 64_000


def test_historian_parse_repair_and_fail_closed():
    good = json.dumps({
        "summary": {"p1": "full", "p2": "essence", "p3": "state", "p4": "gist"},
        "importance": 70, "facts": [], "events": [],
    })
    parsed = H.parse_historian_output(good)
    assert parsed.tiers["p1"] == "full"

    seen = []
    def call(system, user, tokens):
        seen.append(user)
        return {"text": "not json" if len(seen) == 1 else good}

    run = H.run_historian("§E1§ raw", call)
    assert run.ok and run.attempts == 2

    def bad(*_):
        return {"text": "still bad"}
    failed = H.run_historian("span", bad)
    assert not failed.ok and failed.attempts == 2


def test_context_policy_stale_active_cut_without_ttl():
    conn = store.connect(":memory:")
    rows = [
        ("c_001", 1, "behavior", C.BACKED, "h1", None, '["src/a.py"]'),
        ("c_002", 1, "behavior", C.STALE, "h2", None, '["src/b.py"]'),
    ]
    for cid, ts, kind, status, h, ttl, files in rows:
        conn.execute(
            "INSERT INTO claims(id,ts,step,claim,kind,status,hash,ttl_steps,files) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (cid, ts, 1, cid, kind, status, h, ttl, files))
    conn.commit()
    progress_text = """# P:x
G: goal
DONE:
- c_001 ✓ src/a.py hash:h1
NOW: c_001 继续
NEXT:
- (空)
BLOCK: 无
DEBT: 无
CUT:
- legacy
"""
    verdict = SimpleNamespace(checks={"C3_no_stale": "FAIL"}, action="REVERT")
    signals = CP.signals_from(conn, progress_text, verdict)
    assert {"c_002", "src/b.py"} <= signals.pin
    assert signals.boost["c_001"] == 10
    assert "legacy" in signals.cut_terms
