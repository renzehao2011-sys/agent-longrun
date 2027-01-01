"""O3 gate manifest adapter: layered execution in isolated copies.

A manifest declares every check (name/command/scope/cost/side effect/criteria).
The adapter never hardcodes a gate count. Each gate runs in a temporary copy
of the target root so side effects cannot touch the original workspace.
"""
from __future__ import annotations

import fnmatch
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import yaml

from file_criteria import (
    DOES_NOT_HOLD as FILE_DOES_NOT_HOLD,
    UNVERIFIED as FILE_UNVERIFIED,
    combine_verdicts,
    evaluate_all,
)

LAYERS = ("step", "milestone", "irreversible")


class GateManifestError(ValueError):
    """Manifest is invalid or unsupported."""


@dataclass(frozen=True)
class Gate:
    name: str
    command: tuple[str, ...]
    scope: tuple[str, ...] = ("**",)
    cost: str = ""
    side_effect: bool = False
    criteria: str = "exit 0"
    pass_exit_codes: tuple[int, ...] = (0,)
    timeout_s: float = 600.0
    file_criteria: tuple[str, ...] = ()


@dataclass(frozen=True)
class GateManifest:
    gates: tuple[Gate, ...]


@dataclass(frozen=True)
class GateResult:
    name: str
    command: tuple[str, ...]
    scope: tuple[str, ...]
    cost: str
    side_effect: bool
    passed: bool
    status: str
    exit_code: int | None
    elapsed_ms: int
    commit: str
    env: Mapping[str, Any]
    stdout_tail: str
    stderr_tail: str
    error: str = ""
    file_criteria: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class LayerResult:
    layer: str
    requires_review: bool
    results: tuple[GateResult, ...]

    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)


def _seq(value: Any, name: str) -> tuple:
    if value is None:
        raise GateManifestError(f"{name} 不能为空")
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise GateManifestError(f"{name} 必须是列表")
    return tuple(value)


def load_manifest(path: str | pathlib.Path) -> GateManifest:
    data = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("gates"), list):
        raise GateManifestError("manifest 顶层需要 gates 列表")
    gates = []
    names: set[str] = set()
    for raw in data["gates"]:
        if not isinstance(raw, dict):
            raise GateManifestError("每个 gate 必须是对象")
        name = str(raw.get("name") or "").strip()
        if not name or name in names:
            raise GateManifestError(f"gate 名称空或重复：{name!r}")
        names.add(name)
        command = _seq(raw.get("command"), f"{name}.command")
        if not command or any(not isinstance(part, str) or not part for part in command):
            raise GateManifestError(f"{name}.command 必须是非空字符串列表")
        scope = _seq(raw.get("scope", ["**"]), f"{name}.scope")
        pass_codes = _seq(raw.get("pass_exit_codes", [0]),
                          f"{name}.pass_exit_codes")
        if any(not isinstance(code, int) for code in pass_codes):
            raise GateManifestError(f"{name}.pass_exit_codes 必须是整数")
        timeout = float(raw.get("timeout_s", 600.0))
        if timeout <= 0:
            raise GateManifestError(f"{name}.timeout_s 必须 > 0")
        file_criteria = raw.get("file_criteria") or []
        if (not isinstance(file_criteria, (list, tuple))
                or any(not isinstance(item, str) or not item.strip()
                       for item in file_criteria)):
            raise GateManifestError(
                f"{name}.file_criteria 必须是非空字符串列表")
        gates.append(Gate(
            name=name,
            command=tuple(command),
            scope=tuple(str(item) for item in scope),
            cost=str(raw.get("cost", "")),
            side_effect=bool(raw.get("side_effect", False)),
            criteria=str(raw.get("criteria", "exit 0")),
            pass_exit_codes=tuple(pass_codes),
            timeout_s=timeout,
            file_criteria=tuple(str(item) for item in file_criteria),
        ))
    return GateManifest(gates=tuple(gates))


def _matches(scope: Sequence[str], changed_path: str) -> bool:
    if not scope:
        return True
    normalized = changed_path.replace(os.sep, "/")
    return any(fnmatch.fnmatch(normalized, pattern) for pattern in scope)


def select_gates(manifest: GateManifest, layer: str, *,
                 changed_paths: Sequence[str] = ()) -> tuple[Gate, ...]:
    """step = scope-matching subset; milestone/irreversible = all gates."""
    if layer not in LAYERS:
        raise ValueError(f"unknown gate layer: {layer!r}")
    if layer == "step":
        return tuple(
            gate for gate in manifest.gates
            if any(_matches(gate.scope, path) for path in changed_paths)
        )
    return manifest.gates


def _git_commit(root: pathlib.Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=10,
        )
        return out.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _environment() -> dict[str, Any]:
    keys = ("CI", "PAP_OFFLINE", "PAP_SLOT", "PYTHONHASHSEED")
    return {
        "python": platform.python_version(),
        "platform": sys.platform,
        "selected": {key: os.environ[key] for key in keys if key in os.environ},
    }


def _tail(value: Any, limit: int = 2000) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return str(value)[-limit:]


def run_gate(gate: Gate, root: str | pathlib.Path, *,
             isolate: bool = True) -> GateResult:
    """Run one gate; always prefer an isolated copy for safety."""
    root = pathlib.Path(root)
    started = time.perf_counter()
    commit = _git_commit(root)
    env = _environment()
    status = "fail"
    exit_code: int | None = None
    stdout = stderr = ""
    error = ""
    passed = False
    work_root = root
    tempdir = None
    file_results: tuple[Mapping[str, Any], ...] = ()
    try:
        if isolate:
            tempdir = tempfile.TemporaryDirectory(prefix="pap-gate-")
            work_root = pathlib.Path(tempdir.name) / "work"
            shutil.copytree(
                root, work_root, symlinks=True,
                ignore=shutil.ignore_patterns(
                    ".git", "__pycache__", ".pytest_cache"),
            )
        try:
            proc = subprocess.run(
                list(gate.command), cwd=work_root,
                capture_output=True, text=True, timeout=gate.timeout_s,
                env=os.environ.copy(),
            )
            exit_code = proc.returncode
            stdout, stderr = proc.stdout, proc.stderr
            passed = exit_code in gate.pass_exit_codes
            status = "pass" if passed else "fail"
        except FileNotFoundError as exc:
            status, error = "missing", str(exc)
        except subprocess.TimeoutExpired as exc:
            status, error = "timeout", f"timeout after {gate.timeout_s}s"
            stdout, stderr = exc.stdout, exc.stderr
        if gate.file_criteria:
            file_results = tuple(evaluate_all(
                work_root, gate.file_criteria))
            verdict = combine_verdicts(list(file_results))
            if verdict == FILE_DOES_NOT_HOLD:
                passed = False
                if status == "pass":
                    status = "fail"
                error = (error + "; " if error else "") + (
                    "file criteria does not hold")
            elif verdict == FILE_UNVERIFIED:
                passed = False
                if status == "pass":
                    status = "unverified"
                error = (error + "; " if error else "") + (
                    "file criteria UNVERIFIED")
    except FileNotFoundError as exc:
        passed = False
        status, error = "missing", str(exc)
    except subprocess.TimeoutExpired as exc:
        passed = False
        status, error = "timeout", f"timeout after {gate.timeout_s}s"
        stdout, stderr = exc.stdout, exc.stderr
    except Exception as exc:  # crash / isolated copy failure
        passed = False
        status, error = "error", str(exc)
    finally:
        if tempdir is not None:
            tempdir.cleanup()
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return GateResult(
        name=gate.name, command=gate.command, scope=gate.scope,
        cost=gate.cost, side_effect=gate.side_effect,
        passed=passed, status=status, exit_code=exit_code,
        elapsed_ms=elapsed_ms, commit=commit, env=env,
        stdout_tail=_tail(stdout), stderr_tail=_tail(stderr), error=error,
        file_criteria=file_results,
    )


def run_layer(manifest: GateManifest, layer: str,
              root: str | pathlib.Path, *,
              changed_paths: Sequence[str] = (),
              isolate: bool = True) -> LayerResult:
    """Run step subset / all gates; irreversible marks review required."""
    gates = select_gates(manifest, layer, changed_paths=changed_paths)
    results = tuple(run_gate(gate, root, isolate=isolate) for gate in gates)
    return LayerResult(
        layer=layer, requires_review=(layer == "irreversible"),
        results=results,
    )
