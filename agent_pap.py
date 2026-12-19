"""O0 development bridge to the read-only agent-pap checkout.

The final distribution method (minimal package or pinned submodule) is still
open; until it is fixed, callers point at a read-only checkout with
AGENT_PAP_ROOT. No agent-pap source is copied into this repository.
"""
from __future__ import annotations

import os
import pathlib

PINNED_VERSION = "1.6.1"
REFERENCE_COMMIT = "f3d41545f8ed52bb26b337b913d5b010f514cc22"


def find_agent_pap_root() -> pathlib.Path | None:
    """Locate the read-only agent-pap checkout used by the O0 bridge."""
    candidates: list[pathlib.Path] = []
    if os.environ.get("AGENT_PAP_ROOT"):
        candidates.append(pathlib.Path(os.environ["AGENT_PAP_ROOT"]))
    here = pathlib.Path(__file__).resolve()
    candidates.extend([
        here.parent / "vendor" / "agent-pap",
        here.parent.parent / "agent-pap",
        pathlib.Path("/root/workspace/agent-pap"),
    ])
    for candidate in candidates:
        if (candidate / "pap" / "questioner.py").is_file():
            return candidate
    return None
