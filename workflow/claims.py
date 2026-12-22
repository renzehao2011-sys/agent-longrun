"""Minimal T9 answer-claim implementation.

Only the parts used by clarify/requirement_backfill are kept: anchored evidence
hashing, append, and verify. The old claims-TTL aging policy and the old
pipeline's dependency expansion are deliberately not inherited here.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import time
from dataclasses import dataclass

from . import requirements
from . import store

BACKED, STALE, UNBACKED = "BACKED", "STALE", "UNBACKED"


@dataclass
class Evidence:
    type: str
    files: list[str]
    node: str = ""
    count: int | None = None

    def as_json(self) -> str:
        data = {"type": self.type, "files": sorted(self.files), "node": self.node}
        if self.count is not None:
            data["count"] = self.count
        return json.dumps(data, sort_keys=True, ensure_ascii=False)

    @staticmethod
    def from_json(s: str | None) -> "Evidence":
        if not s:
            return Evidence("none", [])
        data = json.loads(s)
        return Evidence(
            data.get("type", "none"), data.get("files", []),
            data.get("node", ""), data.get("count"),
        )


def evidence_hash(root: str | pathlib.Path, files: list[str]) -> str:
    """Hash sorted files; path#anchor hashes only that REQUIREMENTS section."""
    root = pathlib.Path(root)
    h = hashlib.sha256()
    for rel in sorted(files):
        path_part, _, anchor = rel.partition("#")
        p = root / path_part
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        if anchor:
            try:
                text = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                body = b"<missing>"
            else:
                sec = requirements.section(text, anchor)
                body = sec.encode("utf-8") if sec is not None else b"<missing>"
        else:
            body = p.read_bytes() if p.exists() else b"<missing>"
        h.update(body)
        h.update(b"\x1e")
    return h.hexdigest()[:12]


def append(conn: sqlite3.Connection, claim: str, kind: str = "behavior",
           ev: Evidence | None = None, root: str | pathlib.Path = ".",
           ttl_steps: int | None = None, status: str | None = None) -> str:
    st = store.step(conn)
    h = evidence_hash(root, ev.files) if ev and ev.files else None
    if status is None:
        status = BACKED if h else UNBACKED
    for _ in range(8):
        current = conn.execute("SELECT COUNT(*) c FROM claims").fetchone()["c"]
        cid = f"c_{current + 1:03d}"
        try:
            conn.execute(
                "INSERT INTO claims(id,ts,step,kind,claim,evidence,files,hash,"
                "ttl_steps,status,last_verified) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (cid, int(time.time()), st, kind, claim,
                 ev.as_json() if ev else None,
                 json.dumps(sorted(ev.files)) if ev else None,
                 h, ttl_steps, status, int(time.time()) if h else None))
            conn.commit()
            return cid
        except sqlite3.IntegrityError:
            conn.rollback()
            continue
    raise RuntimeError("claims.append: 连续 8 次主键冲突")


def verify(conn: sqlite3.Connection, cid: str,
           root: str | pathlib.Path = ".") -> str:
    row = conn.execute("SELECT * FROM claims WHERE id=?", (cid,)).fetchone()
    if row is None:
        raise KeyError(cid)
    ev = Evidence.from_json(row["evidence"])
    if not ev.files:
        return row["status"]
    h = evidence_hash(root, ev.files)
    new = BACKED if h == row["hash"] else STALE
    conn.execute(
        "UPDATE claims SET status=?, last_verified=? WHERE id=?",
        (new, int(time.time()), cid))
    conn.commit()
    return new


def backed_rows(conn: sqlite3.Connection) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM claims WHERE status=? ORDER BY id", (BACKED,))]


def count(conn: sqlite3.Connection, status: str | None = None) -> int:
    if status:
        return conn.execute("SELECT COUNT(*) c FROM claims WHERE status=?",
                            (status,)).fetchone()["c"]
    return conn.execute("SELECT COUNT(*) c FROM claims").fetchone()["c"]


def due(conn: sqlite3.Connection) -> list[dict]:
    """TTL aging was intentionally not migrated with the T9 minimal claims."""
    return []


def debt_line(conn: sqlite3.Connection) -> str:
    """No TTL debt in the minimal workflow claims store."""
    return "无"
