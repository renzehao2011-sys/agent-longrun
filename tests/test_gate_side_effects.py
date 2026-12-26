"""Retained old gate 10 (ERR-024): offline/run state stays under target root."""
from __future__ import annotations

import pathlib

from gate_adapter import GateManifest
from t15_runtime import build_t15_runtime

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _stat(path: pathlib.Path):
    if not path.exists():
        return None
    info = path.stat()
    return (info.st_size, info.st_mtime_ns)


def test_runtime_database_and_cost_stay_under_target_root(tmp_path):
    repo_db = ROOT / "app.db"
    repo_cost = ROOT / "cost.jsonl"
    db_before = _stat(repo_db)
    cost_before = _stat(repo_cost)
    runtime = build_t15_runtime(
        tmp_path, manifest=GateManifest(gates=()),
        call=lambda *args, **kwargs: {"text": ""},
    )
    try:
        rows = runtime.conn.execute("PRAGMA database_list").fetchall()
        files = [pathlib.Path(row[2]).resolve() for row in rows if row[2]]
        assert files, rows
        assert tmp_path.resolve() in files[0].parents
        assert (tmp_path / "app.db").is_file()
    finally:
        runtime.conn.close()
    assert _stat(repo_db) == db_before
    assert _stat(repo_cost) == cost_before
