"""O0 bridge to the vendored agent-pap source snapshot.

2026-12-22: agent-longrun was detached from the agent-pap git submodule for
standalone development. vendor/agent-pap is now ordinary tracked source with
no nested .git; the locator no longer falls back to the agent-pap main repo.
"""
from __future__ import annotations

import pathlib
import sys

PINNED_VERSION = "1.6.1"
REFERENCE_COMMIT = "231932ae03483865a7f47116cf63d3161ab5e466"


def find_agent_pap_root() -> pathlib.Path | None:
    """Locate this repository's vendored agent-pap snapshot only."""
    here = pathlib.Path(__file__).resolve()
    candidate = here.parent / "vendor" / "agent-pap"
    if (candidate / "pap" / "questioner.py").is_file():
        return candidate
    return None


def import_agent_pap():
    """Import pap from this repository's vendored snapshot."""
    root = find_agent_pap_root()
    if root is None:
        raise RuntimeError("agent-pap checkout not found")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import pap
    return root, pap
