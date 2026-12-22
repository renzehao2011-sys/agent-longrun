"""Minimal local sqlite store for T9 answer/requirement facts.

The old agent-pap store mixed runs/tests/ledger/subs/dedup/claims; this
standalone workflow only owns the meta step counter and claims table needed by
clarify/requirement_backfill. Existing app.db files with extra tables remain
readable because every CREATE is IF NOT EXISTS.
"""
from __future__ import annotations

import pathlib
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, val TEXT);

CREATE TABLE IF NOT EXISTS claims(
  id TEXT PRIMARY KEY, ts INTEGER NOT NULL, step INTEGER NOT NULL,
  kind TEXT, claim TEXT,
  evidence TEXT, files TEXT, hash TEXT,
  ttl_steps INTEGER DEFAULT NULL,
  status TEXT DEFAULT 'UNBACKED',
  last_verified INTEGER
);
"""


def connect(path: str | pathlib.Path = "app.db") -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def step(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT val FROM meta WHERE key='step'").fetchone()
    return int(row["val"]) if row else 0


def bump(conn: sqlite3.Connection, n: int = 1) -> int:
    conn.execute("INSERT OR IGNORE INTO meta(key,val) VALUES('step','0')")
    conn.execute(
        "UPDATE meta SET val = CAST(val AS INTEGER) + ? WHERE key='step'", (n,))
    conn.commit()
    return step(conn)
