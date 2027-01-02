"""V11-T22-HITL: precise, risk-graded operation authorization.

This is an opt-in approval kernel for future T22 full-auto operation
tooling.  It deliberately does not change the current T15 executor paths:
callers must construct a :class:`HitlGate` and call :meth:`require` before a
side effect.  ``mode=off`` is the default and creates no HITL state.

Verdicts:

* ``R0`` read-only / no side effect: no approval.
* ``R1`` scoped, reversible local write.
* ``R2`` higher-impact local operation (e.g. a verification command).
* ``R3`` hard redline (secrets, external/unknown side effect, irreversible,
  path outside the authorized root, malformed or unknown operation).

``R3`` can never be auto-approved or overridden by a model reviewer.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import pathlib
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Mapping

from irreversible import operation_irreversible_reason

try:  # POSIX file locking; tests and this repo run on Linux.
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None

from core.worker import DEFAULT_DENYLIST, normalize_rel

MODES = ("off", "shadow", "ask", "auto", "full")
RISKS = ("R0", "R1", "R2", "R3")
READ_KINDS = {"observe", "read", "file.observe", "file.read"}
WRITE_KINDS = {"mutate", "write", "file.mutate", "file.write"}
COMMAND_KINDS = {"verify", "command.verify"}
SECRET_KEYWORDS = (
    "password", "passwd", "secret", "token", "api_key", "apikey",
    "authorization", "cookie", "credential", "private_key",
)
RISK_ORDER = {risk: index for index, risk in enumerate(RISKS)}


class HitlError(RuntimeError):
    """Invalid HITL state, decision, or lifecycle transition."""


class RiskReviewError(HitlError):
    """The no-tool risk reviewer returned an invalid decision."""


def _sha256_json(value: Any) -> str:
    text = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sanitize(value: Any, depth: int = 0) -> Any:
    """Remove secret-looking values and bound prompt/state sizes."""
    if depth > 4:
        return "[truncated]"
    if isinstance(value, Mapping):
        out = {}
        for key, item in value.items():
            key_text = str(key)
            if any(word in key_text.lower() for word in SECRET_KEYWORDS):
                out[key_text] = "[redacted]"
            else:
                out[key_text] = _sanitize(item, depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_sanitize(item, depth + 1) for item in value[:50]]
    if isinstance(value, str):
        return value if len(value) <= 500 else value[:500] + "…"
    return value


@dataclass(frozen=True)
class OperationRequest:
    kind: str
    params: Mapping[str, Any] = field(default_factory=dict)
    scope: Mapping[str, Any] = field(default_factory=dict)
    actor: str = "executor"
    run_id: str = ""
    reason: str = ""
    evidence_refs: tuple[str, ...] = ()
    side_effect: str = "unknown"       # none | local | external | unknown
    reversible: bool = False

    def canonical(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "params": self.params,
            "scope": self.scope,
            "actor": self.actor,
            "run_id": self.run_id,
            "side_effect": self.side_effect,
            "reversible": bool(self.reversible),
        }

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "params": _sanitize(self.params),
            "scope": _sanitize(self.scope),
            "actor": self.actor,
            "run_id": self.run_id,
            "reason": self.reason,
            "evidence_refs": list(self.evidence_refs),
            "side_effect": self.side_effect,
            "reversible": bool(self.reversible),
        }


def operation_hash(request: OperationRequest) -> str:
    return _sha256_json(request.canonical())


@dataclass(frozen=True)
class HitlPolicy:
    allowed_paths: tuple[str, ...] = ("**",)
    denied_paths: tuple[str, ...] = DEFAULT_DENYLIST
    allowed_commands: tuple[str, ...] = ("pytest", "python", "python3")
    ttl_seconds: float = 300.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed_paths": list(self.allowed_paths),
            "denied_paths": list(self.denied_paths),
            "allowed_commands": list(self.allowed_commands),
            "ttl_seconds": float(self.ttl_seconds),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> "HitlPolicy":
        data = dict(data or {})
        return cls(
            allowed_paths=tuple(str(x) for x in data.get("allowed_paths", ["**"])),
            denied_paths=tuple(
                str(x) for x in data.get("denied_paths", DEFAULT_DENYLIST)),
            allowed_commands=tuple(
                str(x) for x in data.get("allowed_commands",
                                        ["pytest", "python", "python3"])),
            ttl_seconds=float(data.get("ttl_seconds", 300.0)),
        )


@dataclass(frozen=True)
class HitlOutcome:
    status: str                         # allowed | pending | blocked
    risk: str
    reason: str = ""
    request_id: str = ""
    authorization: Mapping[str, Any] | None = None
    mode: str = ""

    @property
    def allowed(self) -> bool:
        return self.status == "allowed"


def _denied(rel: str, patterns: tuple[str, ...]) -> bool:
    name = pathlib.PurePosixPath(rel).name
    for pattern in patterns:
        if fnmatch.fnmatch(rel, pattern):
            return True
        if "/" not in pattern and fnmatch.fnmatch(name, pattern):
            return True
    return False


def _checked_path(root: pathlib.Path, path: Any) -> tuple[str | None, str]:
    if not isinstance(path, str) or not path.strip():
        return None, "missing path"
    try:
        rel = normalize_rel(path)
    except ValueError as exc:
        return None, str(exc)
    try:
        target = (root / rel).resolve()
        target.relative_to(root.resolve())
    except (OSError, ValueError):
        return None, "path is outside authorized root"
    return rel, ""


def classify_operation(root: str | pathlib.Path,
                       request: OperationRequest,
                       policy: HitlPolicy) -> tuple[str, str]:
    """Deterministic risk classification; unknown shapes fail closed."""
    root_path = pathlib.Path(root).expanduser().resolve()
    irreversible_reason = operation_irreversible_reason(
        request, read_kinds=READ_KINDS)
    if irreversible_reason:
        return "R3", irreversible_reason
    if request.side_effect in ("external", "unknown"):
        return "R3", f"side effect {request.side_effect!r} is a hard redline"
    if request.kind in READ_KINDS:
        if request.side_effect != "none":
            return "R3", "read operation must declare side_effect=none"
        rel, error = _checked_path(root_path, request.params.get("path"))
        if rel is None:
            return "R3", error
        if _denied(rel, tuple(policy.denied_paths)):
            return "R3", f"path is denied: {rel}"
        return "R0", "read-only operation"
    if request.kind in WRITE_KINDS:
        if request.side_effect != "local" or request.reversible is not True:
            return "R3", "write must be local and reversible"
        rel, error = _checked_path(root_path, request.params.get("path"))
        if rel is None:
            return "R3", error
        if _denied(rel, tuple(policy.denied_paths)):
            return "R3", f"path is denied: {rel}"
        if not any(fnmatch.fnmatch(rel, pattern)
                   for pattern in policy.allowed_paths):
            return "R3", f"path is outside allowed_paths: {rel}"
        return "R1", "scoped reversible write"
    if request.kind in COMMAND_KINDS:
        if request.side_effect != "local" or request.reversible is not True:
            return "R3", "command must be local and reversible"
        command = request.params.get("command")
        if (not isinstance(command, (list, tuple)) or not command
                or any(not isinstance(part, str) or not part for part in command)):
            return "R3", "command must be a non-empty string list"
        executable = pathlib.PurePosixPath(command[0]).name
        if executable not in policy.allowed_commands:
            return "R3", f"command executable is not allowed: {executable}"
        return "R2", "local verification command"
    return "R3", f"unknown operation kind: {request.kind}"


def validate_risk_review(raw: Any) -> dict[str, Any]:
    """Validate the strict no-tool risk-review response."""
    if not isinstance(raw, Mapping):
        raise RiskReviewError("risk review must be a JSON object")
    if raw.get("protocol") != "hitl-risk-review-v1":
        raise RiskReviewError("protocol must be hitl-risk-review-v1")
    decision = raw.get("decision")
    if decision not in ("allow", "deny", "ask_human"):
        raise RiskReviewError("decision must be allow/deny/ask_human")
    risk = raw.get("risk")
    if risk not in RISKS:
        raise RiskReviewError("risk must be R0/R1/R2/R3")
    if decision == "allow" and risk == "R3":
        raise RiskReviewError("risk reviewer cannot allow R3")
    reason = raw.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise RiskReviewError("reason must be a non-empty string")
    conditions = raw.get("conditions") or []
    if (not isinstance(conditions, list)
            or any(not isinstance(item, str) for item in conditions)):
        raise RiskReviewError("conditions must be a string list")
    unknowns = raw.get("unknowns") or []
    if (not isinstance(unknowns, list)
            or any(not isinstance(item, str) for item in unknowns)):
        raise RiskReviewError("unknowns must be a string list")
    scope = raw.get("scope") or {}
    if not isinstance(scope, Mapping):
        raise RiskReviewError("scope must be an object")
    return {
        "protocol": "hitl-risk-review-v1",
        "decision": decision,
        "risk": risk,
        "reason": reason.strip(),
        "conditions": [str(item) for item in conditions],
        "unknowns": [str(item) for item in unknowns],
        "scope": dict(scope),
    }


class HitlStore:
    """Small atomic store under ``<root>/hitl/``.

    The run metadata contains the epoch.  Starting a new gate rotates the
    epoch and invalidates outstanding pending/approved requests from older
    epochs.  ``hitl/state.json`` stores exact request hashes + sanitized
    summaries; raw secrets are never intentionally persisted.
    """

    def __init__(self, root: str | pathlib.Path):
        self.root = pathlib.Path(root).expanduser().resolve()
        self.dir = self.root / "hitl"
        self.run_path = self.dir / "run.json"
        self.state_path = self.dir / "state.json"
        self.journal_path = self.dir / "journal.jsonl"
        self.lock_path = self.dir / ".lock"

    @property
    def exists(self) -> bool:
        return self.run_path.is_file()

    @contextmanager
    def _lock(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        with self.lock_path.open("a+", encoding="utf-8") as handle:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                if fcntl is not None:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _read_json(self, path: pathlib.Path, default: Any) -> Any:
        if not path.is_file():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise HitlError(f"invalid HITL state {path}: {type(exc).__name__}") from exc

    def _write_json(self, path: pathlib.Path, data: Any) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        os.replace(tmp, path)

    def _journal(self, event: str, data: Mapping[str, Any]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        line = {"event": event, **dict(data)}
        with self.journal_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def _state(self) -> dict[str, Any]:
        data = self._read_json(
            self.state_path, {"version": 1, "requests": {}})
        if not isinstance(data, dict) or not isinstance(
                data.get("requests"), dict):
            raise HitlError("invalid HITL state: requests must be a mapping")
        return data

    def _write_state(self, state: dict[str, Any]) -> None:
        self._write_json(self.state_path, state)

    def get_run(self) -> dict[str, Any] | None:
        data = self._read_json(self.run_path, None)
        if data is None:
            return None
        if not isinstance(data, dict) or not data.get("epoch"):
            raise HitlError("invalid HITL run metadata")
        return data

    def start_run(self, *, mode: str, run_id: str | None = None,
                  epoch: str | None = None, policy: HitlPolicy | None = None,
                  unattended: bool = False, now: float | None = None) -> dict[str, Any]:
        if mode not in MODES or mode == "off":
            raise HitlError("start_run requires an enabled HITL mode")
        policy = policy or HitlPolicy()
        now = time.time() if now is None else float(now)
        with self._lock():
            old = self._read_json(self.run_path, None)
            old = old if isinstance(old, dict) else {}
            run_id = str(run_id or old.get("run_id") or (
                "hitl-" + secrets.token_hex(4)))
            epoch = str(epoch or secrets.token_hex(8))
            state = self._state()
            invalidated = []
            for record in state["requests"].values():
                if (record.get("epoch") != epoch
                        and record.get("status") in ("pending", "approved")):
                    record["status"] = "expired"
                    record["updated_at"] = now
                    record["expired_reason"] = "run epoch rotated"
                    auth = record.get("authorization")
                    if isinstance(auth, dict):
                        auth["revoked_at"] = now
                    invalidated.append(record.get("id"))
            if invalidated:
                self._write_state(state)
                for rid in invalidated:
                    self._journal("request.expired", {
                        "id": rid, "at": now, "reason": "run epoch rotated"})
            run = {
                "version": 1,
                "run_id": run_id,
                "epoch": epoch,
                "mode": mode,
                "policy": policy.to_dict(),
                "unattended": bool(unattended),
                "started_at": now,
            }
            self._write_json(self.run_path, run)
            self._journal("run.started", {
                "at": now, "run_id": run_id, "epoch": epoch, "mode": mode})
            return run

    def list_requests(self, *, current_only: bool = True) -> list[dict[str, Any]]:
        if not self.run_path.is_file() and not self.state_path.is_file():
            return []
        with self._lock():
            run = self.get_run() or {}
            state = self._state()
            records = list(state["requests"].values())
            if current_only and run:
                records = [record for record in records
                           if record.get("epoch") == run.get("epoch")]
            return sorted(records, key=lambda item: (
                item.get("created_at", 0), item.get("id", "")))

    def pending_requests(self) -> list[dict[str, Any]]:
        return [record for record in self.list_requests(current_only=True)
                if record.get("status") == "pending"]

    def get(self, request_id: str) -> dict[str, Any] | None:
        with self._lock():
            return dict(self._state()["requests"].get(request_id) or {}) or None

    def _current_run(self) -> dict[str, Any]:
        run = self.get_run()
        if not run:
            raise HitlError("no active HITL run")
        return run

    def _new_id(self, requests: Mapping[str, Any], request_hash: str) -> str:
        base = "HITL-" + request_hash[:12].upper()
        candidate = base
        serial = 2
        while candidate in requests:
            candidate = f"{base}-{serial}"
            serial += 1
        return candidate

    def find_or_create(self, request: OperationRequest, *,
                       risk: str, risk_reason: str,
                       now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        request_hash = operation_hash(request)
        with self._lock():
            run = self._current_run()
            state = self._state()
            matched = None
            for record in state["requests"].values():
                if (record.get("request_hash") == request_hash
                        and record.get("run_id") == run.get("run_id")
                        and record.get("epoch") == run.get("epoch")
                        and record.get("status") in ("pending", "approved")):
                    authorization = record.get("authorization") or {}
                    expires_at = authorization.get("expires_at")
                    if (record.get("status") == "approved" and expires_at
                            and float(expires_at) <= now):
                        record["status"] = "expired"
                        record["updated_at"] = now
                        record["expired_reason"] = "authorization expired"
                        self._journal("request.expired", {
                            "id": record.get("id"), "at": now,
                            "reason": "authorization expired"})
                        continue
                    matched = record
                    break
            if matched is not None:
                self._write_state(state)
                return dict(matched)
            request_id = self._new_id(state["requests"], request_hash)
            record = {
                "id": request_id,
                "run_id": run.get("run_id"),
                "epoch": run.get("epoch"),
                "kind": request.kind,
                "params": _sanitize(request.params),
                "scope": _sanitize(request.scope),
                "actor": request.actor,
                "reason": request.reason,
                "evidence_refs": list(request.evidence_refs),
                "side_effect": request.side_effect,
                "reversible": bool(request.reversible),
                "request_hash": request_hash,
                "risk": risk,
                "risk_reason": risk_reason,
                "status": "pending",
                "created_at": now,
                "updated_at": now,
                "decision": None,
                "review": None,
                "authorization": None,
            }
            state["requests"][request_id] = record
            self._write_state(state)
            self._journal("request.created", {
                "at": now, "id": request_id, "request_hash": request_hash,
                "risk": risk, "kind": request.kind})
            return dict(record)

    def record_shadow(self, request: OperationRequest, *,
                      risk: str, risk_reason: str,
                      now: float | None = None) -> dict[str, Any]:
        """Record an observed operation without creating an authorization."""
        now = time.time() if now is None else float(now)
        request_hash = operation_hash(request)
        with self._lock():
            run = self._current_run()
            if run.get("mode") != "shadow":
                raise HitlError("shadow recording requires mode=shadow")
            state = self._state()
            request_id = self._new_id(state["requests"], request_hash)
            record = {
                "id": request_id,
                "run_id": run.get("run_id"),
                "epoch": run.get("epoch"),
                "kind": request.kind,
                "params": _sanitize(request.params),
                "scope": _sanitize(request.scope),
                "actor": request.actor,
                "reason": request.reason,
                "evidence_refs": list(request.evidence_refs),
                "side_effect": request.side_effect,
                "reversible": bool(request.reversible),
                "request_hash": request_hash,
                "risk": risk,
                "risk_reason": risk_reason,
                "status": "shadowed",
                "created_at": now,
                "updated_at": now,
                "decision": None,
                "review": None,
                "authorization": None,
            }
            state["requests"][request_id] = record
            self._write_state(state)
            self._journal("request.shadowed", {
                "at": now, "id": request_id, "request_hash": request_hash,
                "risk": risk, "kind": request.kind})
            return dict(record)

    def set_review(self, request_id: str, review: Mapping[str, Any],
                   *, now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError(f"unknown HITL request: {request_id}")
            record["review"] = dict(review)
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.reviewed", {
                "at": now, "id": request_id,
                "decision": review.get("decision"),
                "risk": review.get("risk")})
            return dict(record)

    def grant_auto(self, request_id: str, review: Mapping[str, Any], *,
                   now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            run = self._current_run()
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError(f"unknown HITL request: {request_id}")
            if record.get("status") != "pending":
                raise HitlError("only pending requests can be auto-approved")
            if (record.get("epoch") != run.get("epoch")
                    or record.get("run_id") != run.get("run_id")):
                raise HitlError("request belongs to an old run epoch")
            record["review"] = dict(review)
            record["status"] = "approved"
            record["decision"] = {
                "actor": "risk_reviewer",
                "reason": review.get("reason", ""),
                "at": now,
                "source": "auto",
            }
            record["authorization"] = {
                "id": "AUTH-" + secrets.token_hex(6),
                "granted_by": "auto",
                "granted_at": now,
                "expires_at": now + float(run.get("policy", {}).get(
                    "ttl_seconds", 300.0)),
                "one_time": True,
                "request_hash": record.get("request_hash"),
            }
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.approved", {
                "at": now, "id": request_id, "risk": record.get("risk"),
                "granted_by": "auto"})
            return dict(record)

    def approve(self, request_id: str, *, actor: str = "user",
                reason: str = "", now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            run = self._current_run()
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError(f"unknown HITL request: {request_id}")
            if record.get("status") != "pending":
                raise HitlError(
                    f"only pending requests can be approved (status={record.get('status')})")
            if (record.get("epoch") != run.get("epoch")
                    or record.get("run_id") != run.get("run_id")):
                raise HitlError("request belongs to an old run epoch")
            record["status"] = "approved"
            record["decision"] = {
                "actor": actor, "reason": reason, "at": now, "source": "human"}
            record["authorization"] = {
                "id": "AUTH-" + secrets.token_hex(6),
                "granted_by": actor,
                "granted_at": now,
                "expires_at": now + float(run.get("policy", {}).get(
                    "ttl_seconds", 300.0)),
                "one_time": True,
                "request_hash": record.get("request_hash"),
            }
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.approved", {
                "at": now, "id": request_id, "risk": record.get("risk"),
                "granted_by": actor})
            return dict(record)

    def reject(self, request_id: str, *, actor: str = "user",
               reason: str = "", now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError(f"unknown HITL request: {request_id}")
            if record.get("status") not in ("pending",):
                raise HitlError(
                    f"only pending requests can be rejected (status={record.get('status')})")
            record["status"] = "rejected"
            record["decision"] = {
                "actor": actor, "reason": reason, "at": now, "source": "human"}
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.rejected", {
                "at": now, "id": request_id, "reason": reason})
            return dict(record)

    def revoke(self, request_id: str, *, actor: str = "user",
               reason: str = "", now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError(f"unknown HITL request: {request_id}")
            if record.get("status") not in ("pending", "approved"):
                raise HitlError(
                    f"only pending/approved requests can be revoked (status={record.get('status')})")
            record["status"] = "revoked"
            record["decision"] = {
                "actor": actor, "reason": reason, "at": now, "source": "human"}
            authorization = record.get("authorization")
            if isinstance(authorization, dict):
                authorization["revoked_at"] = now
                authorization["revoked_reason"] = reason
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.revoked", {
                "at": now, "id": request_id, "reason": reason})
            return dict(record)

    def consume(self, request_id: str, *, request_hash: str,
                epoch: str, run_id: str,
                now: float | None = None) -> dict[str, Any]:
        now = time.time() if now is None else float(now)
        with self._lock():
            run = self._current_run()
            if epoch != run.get("epoch") or run_id != run.get("run_id"):
                raise HitlError("authorization belongs to an old run epoch")
            state = self._state()
            record = state["requests"].get(request_id)
            if record is None:
                raise HitlError("authorization request is unavailable")
            if record.get("status") != "approved":
                raise HitlError(
                    f"authorization is not approved (status={record.get('status')})")
            authorization = dict(record.get("authorization") or {})
            expires_at = authorization.get("expires_at")
            if expires_at is not None and float(expires_at) <= now:
                record["status"] = "expired"
                record["updated_at"] = now
                record["expired_reason"] = "authorization expired"
                self._write_state(state)
                self._journal("request.expired", {
                    "at": now, "id": request_id,
                    "reason": "authorization expired"})
                raise HitlError("authorization expired")
            if authorization.get("request_hash") != request_hash:
                raise HitlError("authorization does not match exact operation")
            if authorization.get("revoked_at") is not None:
                raise HitlError("authorization was revoked")
            authorization["consumed_at"] = now
            record["status"] = "consumed"
            record["authorization"] = authorization
            record["updated_at"] = now
            self._write_state(state)
            self._journal("request.consumed", {
                "at": now, "id": request_id,
                "authorization_id": authorization.get("id")})
            return authorization


class HitlGate:
    """Approval facade used by T22/future operation tooling."""

    def __init__(self, root: str | pathlib.Path, *, mode: str = "off",
                 policy: HitlPolicy | None = None,
                 reviewer: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
                 run_id: str | None = None, epoch: str | None = None,
                 unattended: bool = False, store: HitlStore | None = None,
                 now: Callable[[], float] | None = None,
                 rotate: bool = True):
        if mode not in MODES:
            raise ValueError(f"unknown HITL mode: {mode}")
        self.root = pathlib.Path(root).expanduser().resolve()
        self.mode = mode
        self.policy = policy or HitlPolicy()
        self.reviewer = reviewer
        self.unattended = bool(unattended)
        self.store = store or HitlStore(self.root)
        self.now = now or time.time
        if mode == "off":
            self.run_id = str(run_id or "")
            self.epoch = str(epoch or "")
            return
        if rotate:
            run = self.store.start_run(
                mode=mode, run_id=run_id, epoch=epoch,
                policy=self.policy, unattended=self.unattended,
                now=self.now())
            self.run_id = str(run["run_id"])
            self.epoch = str(run["epoch"])
        else:
            run = self.store.get_run()
            if not run:
                raise HitlError("no existing HITL run")
            self.run_id = str(run.get("run_id") or "")
            self.epoch = str(run.get("epoch") or "")

    @classmethod
    def attach(cls, root: str | pathlib.Path, *, reviewer=None,
               unattended: bool | None = None) -> "HitlGate":
        """Re-attach to the active run without rotating its epoch (CLI)."""
        store = HitlStore(root)
        run = store.get_run()
        if not run:
            raise HitlError("no active HITL run")
        gate = cls(
            root, mode=str(run.get("mode", "ask")),
            policy=HitlPolicy.from_dict(run.get("policy")),
            reviewer=reviewer,
            run_id=str(run.get("run_id") or ""),
            epoch=str(run.get("epoch") or ""),
            unattended=bool(run.get("unattended")) if unattended is None
            else bool(unattended),
            store=store, rotate=False)
        return gate

    def _eligible(self, risk: str) -> bool:
        if self.mode == "auto":
            return risk == "R1"
        if self.mode == "full":
            return risk in ("R1", "R2")
        return False

    def _review_payload(self, request: OperationRequest, risk: str,
                        reason: str, request_id: str) -> dict[str, Any]:
        return {
            "protocol": "hitl-risk-review-input-v1",
            "request_id": request_id,
            "operation": request.to_public_dict(),
            "operation_hash": operation_hash(request),
            "deterministic_risk": risk,
            "deterministic_reason": reason,
            "mode": self.mode,
            "unattended": self.unattended,
        }

    def require(self, operation: OperationRequest) -> HitlOutcome:
        if self.mode == "shadow":
            return self.observe(operation)
        risk, reason = classify_operation(
            self.root, operation, self.policy)
        if self.mode == "off":
            if risk == "R3":
                return HitlOutcome("blocked", risk, reason, mode="off")
            return HitlOutcome("allowed", risk, "HITL disabled", mode="off")
        if risk == "R3":
            return HitlOutcome("blocked", risk, reason, mode=self.mode)
        if risk == "R0":
            return HitlOutcome("allowed", risk, reason, mode=self.mode)
        if operation.run_id and operation.run_id != self.run_id:
            return HitlOutcome(
                "blocked", risk, "operation belongs to another run",
                mode=self.mode)
        if not operation.run_id:
            operation = replace(operation, run_id=self.run_id)
        request_hash = operation_hash(operation)
        record = self.store.find_or_create(
            operation, risk=risk, risk_reason=reason, now=self.now())
        request_id = str(record["id"])
        if record.get("status") == "approved":
            try:
                auth = self.store.consume(
                    request_id, request_hash=request_hash,
                    epoch=self.epoch, run_id=self.run_id, now=self.now())
            except HitlError as exc:
                return HitlOutcome(
                    "blocked", risk, str(exc), request_id, mode=self.mode)
            return HitlOutcome(
                "allowed", risk, "approved", request_id, auth, self.mode)
        review = record.get("review")
        if self._eligible(risk) and isinstance(review, Mapping):
            if review.get("decision") == "allow":
                if RISK_ORDER.get(str(review.get("risk")), 99) > RISK_ORDER[risk]:
                    review = {
                        "decision": "ask_human",
                        "risk": review.get("risk"),
                        "reason": "risk reviewer escalated above deterministic risk",
                    }
                else:
                    try:
                        self.store.grant_auto(
                            request_id, review, now=self.now())
                        auth = self.store.consume(
                            request_id, request_hash=request_hash,
                            epoch=self.epoch, run_id=self.run_id,
                            now=self.now())
                    except HitlError as exc:
                        return HitlOutcome(
                            "blocked", risk, str(exc), request_id,
                            mode=self.mode)
                    return HitlOutcome(
                        "allowed", risk, "risk reviewer allowed",
                        request_id, auth, self.mode)
            elif review.get("decision") == "deny":
                return HitlOutcome(
                    "blocked", risk, str(review.get("reason", "risk review denied")),
                    request_id, mode=self.mode)
        if self._eligible(risk) and review is None:
            if self.reviewer is None:
                try:
                    self.store.reject(
                        request_id, actor="risk_reviewer",
                        reason="no-tool risk reviewer unavailable",
                        now=self.now())
                except HitlError:
                    pass
                return HitlOutcome(
                    "blocked", risk, "no-tool risk reviewer unavailable",
                    request_id, mode=self.mode)
            try:
                raw_review = self.reviewer(
                    self._review_payload(operation, risk, reason, request_id))
                review = validate_risk_review(raw_review)
            except Exception as exc:  # fail closed for invalid/truncated review
                failure = f"risk review failed closed: {type(exc).__name__}: {exc}"
                try:
                    self.store.reject(
                        request_id, actor="risk_reviewer",
                        reason=failure, now=self.now())
                except HitlError:
                    pass
                return HitlOutcome(
                    "blocked", risk, failure,
                    request_id, mode=self.mode)
            self.store.set_review(request_id, review, now=self.now())
            if review["decision"] == "deny":
                self.store.reject(
                    request_id, actor="risk_reviewer",
                    reason=review["reason"], now=self.now())
                return HitlOutcome(
                    "blocked", risk, review["reason"], request_id,
                    mode=self.mode)
            if review["decision"] == "allow":
                if RISK_ORDER[review["risk"]] > RISK_ORDER[risk]:
                    review = {
                        "decision": "ask_human",
                        "risk": review["risk"],
                        "reason": "risk reviewer escalated above deterministic risk",
                    }
                    self.store.set_review(request_id, review, now=self.now())
                else:
                    try:
                        self.store.grant_auto(
                            request_id, review, now=self.now())
                        auth = self.store.consume(
                            request_id, request_hash=request_hash,
                            epoch=self.epoch, run_id=self.run_id,
                            now=self.now())
                    except HitlError as exc:
                        return HitlOutcome(
                            "blocked", risk, str(exc), request_id,
                            mode=self.mode)
                    return HitlOutcome(
                        "allowed", risk, "risk reviewer allowed",
                        request_id, auth, self.mode)
        if self.unattended:
            return HitlOutcome(
                "blocked", risk,
                "human approval required but run is unattended",
                request_id, mode=self.mode)
        return HitlOutcome(
            "pending", risk,
            "human approval required", request_id, mode=self.mode)

    def observe(self, operation: OperationRequest) -> HitlOutcome:
        """Record a shadow operation without granting/blocking execution."""
        if self.mode != "shadow":
            raise HitlError("observe requires mode=shadow")
        risk, reason = classify_operation(self.root, operation, self.policy)
        if operation.run_id and operation.run_id != self.run_id:
            return HitlOutcome(
                "shadowed", risk, "operation belongs to another run",
                mode=self.mode)
        if not operation.run_id:
            operation = replace(operation, run_id=self.run_id)
        record = self.store.record_shadow(
            operation, risk=risk, risk_reason=reason, now=self.now())
        return HitlOutcome(
            "shadowed", risk, reason, str(record["id"]), mode=self.mode)

    def amend(self, request_id: str, *, params: Mapping[str, Any] | None = None,
              scope: Mapping[str, Any] | None = None,
              reason: str = "", now: float | None = None) -> dict[str, Any]:
        """Amend a pending/approved request; the old authorization is invalid."""
        record = self.store.get(request_id)
        if not record:
            raise HitlError(f"unknown HITL request: {request_id}")
        if record.get("status") not in ("pending", "approved"):
            raise HitlError(
                f"only pending/approved requests can be amended "
                f"(status={record.get('status')})")
        now = self.now() if now is None else float(now)
        operation = OperationRequest(
            kind=str(record["kind"]),
            params=dict(params if params is not None else record.get("params") or {}),
            scope=dict(scope if scope is not None else record.get("scope") or {}),
            actor=str(record.get("actor") or "executor"),
            run_id=str(record.get("run_id") or ""),
            reason=reason or str(record.get("reason") or ""),
            evidence_refs=tuple(record.get("evidence_refs") or ()),
            side_effect=str(record.get("side_effect") or "unknown"),
            reversible=bool(record.get("reversible")),
        )
        risk, risk_reason = classify_operation(
            self.root, operation, self.policy)
        if risk == "R3":
            raise HitlError(f"amended operation is a hard redline: {risk_reason}")
        self.store.revoke(
            request_id, actor="user", reason=reason or "amended", now=now)
        return self.store.find_or_create(
            operation, risk=risk, risk_reason=risk_reason, now=now)


def make_operation_authorizer(
    gate: HitlGate,
    *,
    approver: Callable[[HitlOutcome, OperationRequest], bool] | None = None,
    actor: str = "executor",
) -> Callable[[str, Mapping[str, Any]], None]:
    """Build a Worker authorize callback with optional interactive approval.

    A ``pending`` request is passed to ``approver``; only an explicit true
    approves it through the HITL store and consumes the exact authorization.
    ``blocked`` and unanswered ``pending`` operations fail closed with the
    request id in the error text.
    """

    def authorize(kind: str, params: Mapping[str, Any]) -> None:
        operation = OperationRequest(
            kind=kind, params=dict(params), actor=actor,
            run_id=gate.run_id, side_effect="local", reversible=True,
        )
        outcome = gate.require(operation)
        if (outcome.status == "pending" and approver is not None
                and outcome.request_id):
            try:
                approved = bool(approver(outcome, operation))
            except Exception:
                approved = False
            if approved:
                gate.store.approve(
                    outcome.request_id, actor="user",
                    reason="interactive approval")
                outcome = gate.require(operation)
        if outcome.status in ("allowed", "shadowed"):
            return
        detail = f"HITL {outcome.status} {outcome.risk}: {outcome.reason}"
        if outcome.request_id:
            detail += f" request_id={outcome.request_id}"
        raise PermissionError(detail)

    return authorize
