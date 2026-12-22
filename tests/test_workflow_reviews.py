"""Moved T13/T14 review archive and local inspect module."""
from __future__ import annotations

from types import SimpleNamespace

from workflow import inspect as I
from workflow import reviews, reviews_query as RQ
from workflow import store


def _verdict():
    checks = {
        "C1_goal_live": "PASS", "C2_evidence": "FAIL",
        "C3_no_stale": "PASS", "C4_unbacked_ttl": "PASS",
        "C5_single_next": "PASS", "C6_test_roi": "FAIL",
        "C7_cut_respected": "PASS",
    }
    return SimpleNamespace(checks=checks, score=0.71, action="NARROW",
                           reasons=["ttl 过期:c_001"])


def test_reviews_archive_and_read(tmp_path):
    rid = reviews.archive(_verdict(), root=tmp_path, diff_stat=" a.py | 2 +-")
    assert rid == "R001"
    rec = RQ.load(rid, tmp_path)
    assert len(rec["checks"]) == 7 and rec["action"] == "NARROW"
    idx = RQ.index(tmp_path)
    assert idx[0]["id"] == "R001"


def test_inspect_smoke_without_test_table(tmp_path):
    conn = store.connect(tmp_path / "app.db")
    target = tmp_path / "src/a.py"
    target.parent.mkdir()
    target.write_text("x=1\n", encoding="utf-8")
    report = I.inspect(
        tmp_path, conn, claimed="PASS", changed_files=["src/a.py"],
        test_node="tests/test_a.py", mandate={"scope": {"paths": ["src/a.py"]}})
    assert report.checks["E1_change_nonempty"] == "PASS"
    assert report.checks["E4_in_scope"] == "PASS"
