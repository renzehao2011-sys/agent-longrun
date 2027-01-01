"""V11-T7-RECALL: offset recall, scopes, lifecycle and T9 authority split."""
from __future__ import annotations

from workflow import requirements as R
from workflow.context import (
    ContextArchive,
    TIERS,
)


def test_offset_recall_and_authority(tmp_path):
    archive = ContextArchive(protected_tokens=0)
    eid = archive.add(
        "observation", "0123456789", key="src/a.py",
        user="u1", thread="t1", checkpoint="c1")
    first = archive.recall(eid, offset=2, limit=4)
    assert first.status == "ok"
    assert first.text == "2345"
    assert first.next_offset == 6
    assert first.total_chars == 10
    assert first.authority == "history"
    second = archive.read(eid, offset=6, limit=4)
    assert second.text == "6789"
    assert second.next_offset is None
    assert archive.recall(eid, user="u2").status == "unavailable"
    assert archive.recall("§E999§").status == "unavailable"
    assert archive.recall("not-a-pointer").status == "unavailable"


def test_scope_filters_search_and_recall():
    archive = ContextArchive(protected_tokens=0)
    a = archive.add("observation", "alpha token", user="u1",
                    thread="t1", checkpoint="c1")
    b = archive.add("observation", "alpha other", user="u2",
                    thread="t1", checkpoint="c2")
    hit_a = archive.search("alpha", user="u1", thread="t1", checkpoint="c1")
    assert [hit.pointer for hit in hit_a.hits] == [archive.pointer(a)]
    assert hit_a.authority == "history"
    hit_b = archive.search("alpha", user="u2")
    assert [hit.pointer for hit in hit_b.hits] == [archive.pointer(b)]
    assert archive.search("alpha", user="nobody").hits == ()
    assert archive.recall(a, user="u2").status == "unavailable"
    assert archive.recall(b, user="u2", checkpoint="c2").status == "ok"


def test_retention_limit_partial_expiry_and_scope_persistence():
    archive = ContextArchive(protected_tokens=0, retention_limit=2)
    old = archive.add("observation", "old alpha", key="src/old.py")
    keep = archive.add("observation", "keep beta", key="src/keep.py")
    cid = archive.compact(
        [old, keep],
        tiers={tier: f"summary-{tier}" for tier in TIERS},
        importance=60, created=1)
    new = archive.add("observation", "new gamma", key="src/new.py")
    assert archive.entry(old).retention_expired is True
    assert archive.entry(keep).retention_expired is False
    assert archive.recall(old).status == "unavailable"
    partial = archive.recall(f"§C{cid}§")
    assert partial.status == "partially_expired"
    assert "keep beta" in partial.text
    assert "old alpha" not in partial.text
    assert partial.expired_entries == (old,)
    search = archive.search("old")
    assert search.status == "partially_expired"
    assert archive.pointer(old) not in [hit.pointer for hit in search.hits]
    restored = ContextArchive.from_dict(archive.to_dict())
    assert restored.entry(old).retention_expired is True
    assert restored.entry(new).key == "src/new.py"
    assert restored.recall(f"§C{cid}§").status == "partially_expired"


def test_t9_current_authorization_is_separate_from_archive_history():
    req = (
        "## A1\n"
        "- 字段：scope\n- 问题：范围？\n- 选项：只改 a | 连 b\n"
        "- 默认：只改 a\n- 回答：连 b\n- 来源：user\n"
    )
    current = R.current_authorization(req)
    assert current["A1"]["answer"] == "连 b"
    assert current["A1"]["authority"] == "current"
    archive = ContextArchive(protected_tokens=0)
    eid = archive.add("history.answer", "A1 旧回答：只改 a",
                      checkpoint="old", user="u1")
    recalled = archive.recall(eid)
    assert recalled.authority == "history"
    assert "旧回答" in recalled.text
    assert current["A1"]["answer"] == "连 b"
