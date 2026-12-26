"""Guard: the repository no longer imports the vendored agent-pap core."""
from __future__ import annotations

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _imports(path: pathlib.Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def test_no_vendor_snapshot_or_legacy_backend_imports():
    assert not (ROOT / "vendor").exists()
    forbidden = {"pap", "agent_pap", "agent_pap_executor"}
    offenders = []
    for path in ROOT.rglob("*.py"):
        if any(part in {".venv", ".git", "__pycache__"} for part in path.parts):
            continue
        for name in _imports(path):
            top = name.split(".", 1)[0]
            if top in forbidden:
                offenders.append(f"{path.relative_to(ROOT)}: {name}")
    assert not offenders, offenders
