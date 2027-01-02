"""Own workspace executor: observe / write / verify under explicit scope.

Only files matching the task's writable patterns may be modified; a denylist
always wins.  Every edit returns whether the file's content actually changed so
the runner can refuse "no diff but PASS" outcomes.
"""
from __future__ import annotations

import ast
import difflib
import fnmatch
import hashlib
import json
import pathlib
import subprocess
import sys
import textwrap
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

import yaml

from workflow import code_anchors

DEFAULT_DENYLIST = (
    "docs/drafts/**",
    ".env",
    "**/.env",
    ".env.*",
    "**/.env.*",
    "**/*.pem",
    "**/.git/**",
)

ANCHOR_MIN_LINES = 40
MAX_DETAIL_BYTES = 32000
BIG_FILE_LINES = 150
TEXT_SUFFIXES = (".json", ".yaml", ".yml", ".md", ".txt", ".toml", ".ini", ".cfg")


def normalize_rel(path: str | pathlib.Path) -> str:
    raw = str(path).replace("\\", "/").strip()
    if not raw:
        raise ValueError("路径为空")
    if raw.startswith("/") or pathlib.PurePosixPath(raw).is_absolute():
        raise ValueError(f"路径必须是仓库内相对路径：{raw!r}")
    parts = pathlib.PurePosixPath(raw).parts
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"路径不允许 . 或 ..：{raw!r}")
    return "/".join(parts)


def is_test_path(rel: str) -> bool:
    parts = pathlib.PurePosixPath(rel).parts
    if "tests" in parts:
        return True
    name = parts[-1] if parts else rel
    return name.startswith("test_") or name.endswith("_test.py")


def _denied(rel: str, patterns: tuple[str, ...]) -> bool:
    name = pathlib.PurePosixPath(rel).name
    for pattern in patterns:
        if fnmatch.fnmatch(rel, pattern):
            return True
        if "/" not in pattern and fnmatch.fnmatch(name, pattern):
            return True
    return False


def _stat(old: str, new: str) -> str:
    plus = minus = 0
    for line in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm=""):
        if line.startswith("+") and not line.startswith("+++"):
            plus += 1
        elif line.startswith("-") and not line.startswith("---"):
            minus += 1
    return f"+{plus}/-{minus}"


def _signature(fn):
    args = fn.args
    return (
        tuple(arg.arg for arg in args.args),
        len(args.defaults),
        args.vararg.arg if args.vararg else None,
        args.kwarg.arg if args.kwarg else None,
    )


def _find_function(tree, name: str):
    if "." in name:
        scope = tree
        parts = name.split(".")
        for index, part in enumerate(parts):
            found = None
            next_scope = None
            for node in getattr(scope, "body", []):
                if (
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == part
                ):
                    found = node
                    break
                if isinstance(node, ast.ClassDef) and node.name == part:
                    next_scope = node
                    break
            if found is not None:
                return found
            if next_scope is None:
                return None
            scope = next_scope
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    return None


def _assignment_names(node) -> list[str]:
    names: list[str] = []
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                names.append(target.id)
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        names.append(node.target.id)
    return names


def _find_assignment(tree, name: str):
    """Find a module/class-level assignment (e.g. a constant) by name."""
    if "." in name:
        parts = name.split(".")
        scope = tree
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            for node in getattr(scope, "body", []):
                if last and part in _assignment_names(node):
                    return node
                if not last and isinstance(node, ast.ClassDef) and node.name == part:
                    scope = node
                    break
            else:
                return None
        return None
    body = list(getattr(tree, "body", []))
    while body:
        scope_body, next_body = body, []
        for node in scope_body:
            if name in _assignment_names(node):
                return node
            if isinstance(node, ast.ClassDef):
                next_body.extend(node.body)
        body = next_body
    return None


def _assigned_names(tree) -> list[str]:
    names: list[str] = []
    for node in getattr(tree, "body", []):
        names.extend(_assignment_names(node))
    return names


@dataclass
class Observation:
    target: str
    exists: bool
    sha: str = ""
    size: int = 0
    lines: int = 0
    anchors: str = ""
    text: str = ""
    note: str = ""


@dataclass
class VerifyResult:
    ok: bool
    verdict: str
    detail: str = ""
    tests: tuple[str, ...] = ()
    returncode: int | None = None
    output: str = field(default="", repr=False)


class Worker:
    def __init__(
        self,
        root: str | pathlib.Path,
        writable_patterns: list[str] | tuple[str, ...],
        *,
        deny_patterns: tuple[str, ...] = DEFAULT_DENYLIST,
        anchor_min_lines: int = ANCHOR_MIN_LINES,
        max_detail_bytes: int = MAX_DETAIL_BYTES,
        big_file_lines: int = BIG_FILE_LINES,
        authorize: Callable[[str, Mapping[str, Any]], None] | None = None,
    ) -> None:
        self.root = pathlib.Path(root).resolve()
        self.writable_patterns = tuple(str(p).replace("\\", "/") for p in writable_patterns)
        self.deny_patterns = tuple(deny_patterns)
        self.anchor_min_lines = anchor_min_lines
        self.max_detail_bytes = max_detail_bytes
        self.big_file_lines = big_file_lines
        self.authorize = authorize

    # ── path checks ─────────────────────────────────────────────

    def rel(self, path: str | pathlib.Path) -> str:
        rel = normalize_rel(path)
        target = (self.root / rel).resolve(strict=False)
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise PermissionError(f"路径越出工作区：{rel}") from exc
        if _denied(rel, self.deny_patterns):
            raise PermissionError(f"路径在 denylist：{rel}")
        return rel

    def allowed_write(self, path: str | pathlib.Path) -> str:
        rel = self.rel(path)
        if not any(fnmatch.fnmatch(rel, pattern) for pattern in self.writable_patterns):
            raise PermissionError(f"{rel} 不在可写范围")
        return rel

    def _authorize_write(self, rel: str, text: str) -> None:
        if self.authorize is not None:
            self.authorize("file.write", {
                "path": rel,
                "content_sha256": hashlib.sha256(
                    text.encode("utf-8")).hexdigest(),
            })

    # ── observe ─────────────────────────────────────────────────

    def observe(self, target: str, detail: bool = False) -> Observation:
        rel = self.rel(target)
        path = self.root / rel
        if not path.exists():
            return Observation(rel, False)
        if path.is_dir():
            names = sorted(p.name for p in path.iterdir() if p.is_file())
            return Observation(
                rel, True, "", len(names), 0, "",
                note="目录，包含：" + ", ".join(names[:40]),
            )
        try:
            raw = path.read_bytes()
        except OSError as exc:
            return Observation(rel, True, "", 0, 0, note=f"读取失败：{exc.strerror}")
        sha = hashlib.sha256(raw).hexdigest()[:12]
        lines = len(raw.decode("utf-8", "replace").splitlines())
        try:
            source = raw.decode("utf-8")
        except UnicodeDecodeError:
            return Observation(rel, True, sha, len(raw), lines, note="非 UTF-8 文件")

        if detail:
            if len(raw) > self.max_detail_bytes:
                note = (
                    f"文件 {len(raw)} 字节超过上限 {self.max_detail_bytes}，"
                    "不提供半截源码；已给结构锚点，请按函数观察或编辑。"
                )
                anchors = ""
                if path.suffix == ".py":
                    try:
                        anchors = code_anchors.anchors(source)
                    except SyntaxError:
                        anchors = ""
                return Observation(rel, True, sha, len(raw), lines, anchors, note=note)
            return Observation(rel, True, sha, len(raw), lines, text=source)

        if path.suffix == ".py":
            if lines < self.anchor_min_lines:
                return Observation(rel, True, sha, len(raw), lines, text=source)
            try:
                anchors = code_anchors.anchors(source)
            except SyntaxError:
                return Observation(rel, True, sha, len(raw), lines, text=source)
            return Observation(rel, True, sha, len(raw), lines, anchors=anchors)
        if path.suffix in TEXT_SUFFIXES and len(raw) <= self.max_detail_bytes:
            return Observation(rel, True, sha, len(raw), lines, text=source)
        return Observation(rel, True, sha, len(raw), lines)

    # ── writes ──────────────────────────────────────────────────

    def act(self, target: str, new_text: str) -> dict:
        rel = self.allowed_write(target)
        path = self.root / rel
        existed = path.exists()
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        diff = "".join(difflib.unified_diff(
            old.splitlines(True), new_text.splitlines(True),
            fromfile=f"a/{rel}", tofile=f"b/{rel}",
        ))
        changed = new_text != old
        if changed:
            self._authorize_write(rel, new_text)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new_text, encoding="utf-8")
        return {
            "applied": True,
            "changed": changed,
            "action": "replaced" if existed else "created",
            "diff": diff,
            "stat": _stat(old, new_text),
            "hash": hashlib.sha256(new_text.encode("utf-8")).hexdigest()[:12],
        }

    def set_docstring(self, target: str, name: str, new_doc: str) -> dict:
        rel = self.allowed_write(target)
        path = self.root / rel
        old = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(old)
        except SyntaxError as exc:
            raise ValueError(f"{rel} 本身不是合法 Python：{exc.msg}") from exc
        fn = _find_function(tree, name)
        if fn is None:
            raise KeyError(f"{rel} 里没有 def {name}")
        doc = new_doc.strip()
        for quote in ('"""', "'''"):
            if doc.startswith(quote) and doc.endswith(quote) and len(doc) > 5:
                doc = doc[3:-3].strip()
        if not doc:
            raise ValueError(f"{name} 的新 docstring 是空的")
        lines = old.splitlines(True)
        first = fn.body[0]
        has_doc = (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        )
        if has_doc:
            start, end = first.lineno - 1, first.end_lineno
            indent = " " * first.col_offset
        else:
            start = end = first.lineno - 1
            indent = " " * first.col_offset
        body = (
            f'{indent}"""\n'
            + "".join(
                f"{indent}{line}\n" if line.strip() else "\n"
                for line in doc.splitlines()
            )
            + f'{indent}"""\n'
        )
        text = "".join(lines[:start]) + body + "".join(lines[end:])
        try:
            new_tree = ast.parse(text)
        except SyntaxError as exc:
            raise ValueError(f"{name} 改完不是合法 Python：{exc.msg}") from exc
        new_fn = _find_function(new_tree, name)
        if new_fn is None:
            raise ValueError(f"改完找不到 def {name}")
        if _signature(new_fn) != _signature(fn):
            raise ValueError(f"{name} 的签名被改了，但这次只该换 docstring")
        changed = text != old
        if changed:
            self._authorize_write(rel, text)
            path.write_text(text, encoding="utf-8")
        diff = "".join(difflib.unified_diff(
            old.splitlines(True), text.splitlines(True),
            fromfile=f"a/{rel}", tofile=f"b/{rel}",
        ))
        return {
            "applied": True,
            "changed": changed,
            "action": "replaced",
            "stat": _stat(old, text),
            "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
            "diff": diff,
            "docstring_only": True,
        }

    def replace_function(
        self,
        target: str,
        name: str,
        new_src: str,
        *,
        allow_signature_change: bool = False,
    ) -> dict:
        rel = self.allowed_write(target)
        path = self.root / rel
        if not path.exists():
            raise FileNotFoundError(rel)
        old = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(old)
        except SyntaxError as exc:
            raise ValueError(
                f"{rel} 当前不是合法 Python：{exc.msg}（第 {exc.lineno} 行）"
            ) from exc
        node = _find_function(tree, name)
        assign_node = _find_assignment(tree, name) if node is None else None
        leaf = name.rsplit(".", 1)[-1]
        # 模型常按类内缩进给出方法源码；先统一去掉公共缩进再解析，
        # 插回原位置时按原函数节点的列偏移重新缩进。
        body = textwrap.dedent(new_src.strip("\n")).rstrip("\n") + "\n"
        try:
            new_tree = ast.parse(body)
        except SyntaxError as exc:
            raise ValueError(f"{name} 的新源码不是合法 Python：{exc.msg}") from exc
        defs = [
            item.name
            for item in new_tree.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        if node is None and assign_node is not None:
            if leaf not in _assigned_names(new_tree):
                raise ValueError(
                    f"代码块里没有对 {name} 的赋值，无法替换该变量。"
                    f"请写完整赋值语句，例如 `{leaf} = ...`。"
                )
            lines = old.splitlines(True)
            start = assign_node.lineno - 1
            end = assign_node.end_lineno
            insert = textwrap.indent(
                body, " " * max(0, assign_node.col_offset))
            text = "".join(lines[:start]) + insert + "".join(lines[end:])
            try:
                ast.parse(text)
            except SyntaxError as exc:
                raise ValueError(f"{name} 改完不是合法 Python：{exc.msg}") from exc
            changed = text != old
            if changed:
                self._authorize_write(rel, text)
                path.write_text(text, encoding="utf-8")
            diff = "".join(difflib.unified_diff(
                old.splitlines(True), text.splitlines(True),
                fromfile=f"a/{rel}", tofile=f"b/{rel}",
            ))
            return {
                "applied": True,
                "changed": changed,
                "action": "replaced",
                "assignment": True,
                "diff": diff,
                "stat": _stat(old, text),
                "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
            }
        if node is None:
            if "." in name:
                raise ValueError(
                    f"找不到 {name}：目标类/方法/变量不存在。"
                )
            if defs and leaf not in defs:
                raise ValueError(
                    f"代码块里写的是 def {defs[0]}，但 DELTA 指定的目标是 {name}。"
                    f"请写 def {name} 的完整源码。"
                )
            if not defs:
                raise ValueError(f"代码块里没有 def {name}，无法新增函数")
            text = old.rstrip("\n") + "\n\n\n" + body
            try:
                ast.parse(text)
            except SyntaxError as exc:
                raise ValueError(f"新增 {name} 后不是合法 Python：{exc.msg}") from exc
            diff = "".join(difflib.unified_diff(
                old.splitlines(True), text.splitlines(True),
                fromfile=f"a/{rel}", tofile=f"b/{rel}",
            ))
            self._authorize_write(rel, text)
            path.write_text(text, encoding="utf-8")
            return {
                "applied": True,
                "changed": True,
                "action": "added",
                "diff": diff,
                "stat": _stat(old, text),
                "added": name,
                "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
            }
        new_fn = _find_function(new_tree, leaf)
        if new_fn is None:
            raise ValueError(
                f"你写的代码里没有 def {name} —— 任务要求修改它，不是改名或删除。"
                f"请保持函数名 `{name}` 不变，只改函数体内的实现。"
            )
        if not allow_signature_change and _signature(new_fn) != _signature(node):
            raise ValueError(
                f"{name} 的参数列表被改了：{_signature(node)[0]} → "
                f"{_signature(new_fn)[0]}。任务没有要求改签名。"
                f"请保持原签名 {_signature(node)[0]} 不变，只改函数体里的实现。"
            )
        lines = old.splitlines(True)
        start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
        end = node.end_lineno
        removed = end - start
        added = body.count("\n")
        if removed >= 12 and added < removed * 0.5:
            raise ValueError(
                f"{name} 原来 {removed} 行，你只写了 {added} 行。"
                "如果只是改其中一处，请保留其余部分，不要整份重写。"
            )
        insert = textwrap.indent(body, " " * max(0, node.col_offset))
        text = "".join(lines[:start]) + insert + "".join(lines[end:])
        changed = text != old
        if changed:
            self._authorize_write(rel, text)
            path.write_text(text, encoding="utf-8")
        diff = "".join(difflib.unified_diff(
            old.splitlines(True), text.splitlines(True),
            fromfile=f"a/{rel}", tofile=f"b/{rel}",
        ))
        return {
            "applied": True,
            "changed": changed,
            "action": "replaced",
            "diff": diff,
            "stat": _stat(old, text),
            "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
        }

    def json_pointer_set(self, target: str, pointer: str, value) -> dict:
        rel = self.allowed_write(target)
        path = self.root / rel
        suffix = path.suffix
        if suffix not in (".json", ".yaml", ".yml"):
            raise ValueError(f"pointer set 只支持 JSON/YAML 配置：{rel}")
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        try:
            if suffix == ".json":
                data = json.loads(old) if old.strip() else {}
            else:
                data = yaml.safe_load(old) if old.strip() else {}
        except (json.JSONDecodeError, yaml.YAMLError) as exc:
            raise ValueError(f"{rel} 不是合法的 {suffix} 文件：{exc}") from exc
        keys = [key for key in pointer.strip("/").split("/") if key]
        if not keys:
            raise ValueError("pointer 为空")
        cur = data
        for key in keys[:-1]:
            if not isinstance(cur, dict):
                raise ValueError(f"pointer 中途不是对象：{pointer}")
            cur = cur.setdefault(key, {})
        if not isinstance(cur, dict):
            raise ValueError(f"pointer 父级不是对象：{pointer}")
        cur[keys[-1]] = value
        if suffix == ".json":
            text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        else:
            text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        changed = text != old
        if changed:
            self._authorize_write(rel, text)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return {
            "applied": True,
            "changed": changed,
            "diff": "",
            "stat": _stat(old, text),
            "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
        }

    # ── verify ──────────────────────────────────────────────────

    def verify(self, test_paths: list[str] | tuple[str, ...], *, timeout: int = 120) -> VerifyResult:
        paths = [normalize_rel(path) for path in test_paths]
        if not paths:
            raise ValueError("verify 没有测试文件")
        command = [
            sys.executable, "-m", "pytest", *paths, "-q", "--no-header"]
        if self.authorize is not None:
            self.authorize("command.verify", {"command": list(command)})
        try:
            result = subprocess.run(
                command,
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return VerifyResult(False, "FAIL(E_TIMEOUT)", "timeout", tuple(paths))
        passed = result.returncode == 0
        out = (result.stdout or result.stderr or "").strip()
        lines = out.splitlines()
        if passed:
            return VerifyResult(
                True, "PASS(1.000)",
                (lines[-1][:120] if lines else ""), tuple(paths), result.returncode, out,
            )
        failed = [line.strip() for line in lines if line.startswith(("FAILED", "ERROR"))][:2]
        errors = [line.strip() for line in lines if line.startswith("E   ")][:2]
        summary = lines[-1][:60] if lines else ""
        body = " | ".join(failed + errors)
        detail = ((body + " || " + summary) if body else summary)[:500]
        return VerifyResult(
            False, "FAIL(E1)", detail, tuple(paths), result.returncode, out,
        )
