#!/usr/bin/env python3
"""Check relative links in repository Markdown and notebooks.

Default scope: README.md, README.en.md, CHANGELOG.md, docs/, notebooks/.
External URLs are not fetched; local files, directories, and Markdown heading
anchors are validated. Extra files or directories can be passed as arguments.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PATHS = ("README.md", "README.en.md", "CHANGELOG.md", "docs", "notebooks")

_LINK_RE = re.compile(
    r"\]\(\s*(?:<(?P<angle>[^>\n]+)>|(?P<plain>[^)\s]+))"
    r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)"
)
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def _strip_code(text: str) -> str:
    """Blank out fenced/inline code and HTML comments, preserving line numbers."""
    lines = []
    fence = None
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if fence is None:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                fence = stripped[:3]
                lines.append("\n" if line.endswith("\n") else "")
                continue
            lines.append(line)
        else:
            if stripped.startswith(fence):
                fence = None
            lines.append("\n" if line.endswith("\n") else "")
    text = "".join(lines)
    text = re.sub(
        r"<!--.*?-->",
        lambda match: "\n" * match.group(0).count("\n"),
        text,
        flags=re.S,
    )
    return re.sub(r"`+[^`\n]*`+", " ", text)


def _slugify(label: str) -> str:
    """Approximate GitHub's heading anchor slug for local documentation."""
    label = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", label)
    label = re.sub(r"<[^>]+>", "", label)
    label = label.replace("`", "")
    slug = []
    for char in label.strip().lower():
        if char.isalnum() or char in "-_":
            slug.append(char)
        elif char.isspace():
            slug.append("-")
    return "".join(slug)


def _heading_anchors(text: str) -> set[str]:
    counts: dict[str, int] = {}
    anchors: set[str] = set()
    for line in _strip_code(text).splitlines():
        match = _HEADING_RE.match(line)
        if not match:
            continue
        base = _slugify(match.group(2))
        count = counts.get(base, 0)
        counts[base] = count + 1
        anchors.add(base if count == 0 else f"{base}-{count}")
    return anchors


def _document_text(path: pathlib.Path) -> str:
    if path.suffix.lower() == ".ipynb":
        data = json.loads(path.read_text(encoding="utf-8"))
        cells = data.get("cells", [])
        return "\n\n".join(
            "".join(cell.get("source", []))
            for cell in cells
            if cell.get("cell_type") == "markdown"
        )
    return path.read_text(encoding="utf-8")


def _iter_links(text: str):
    clean = _strip_code(text)
    for match in _LINK_RE.finditer(clean):
        target = (match.group("angle") or match.group("plain") or "").strip()
        line = clean.count("\n", 0, match.start()) + 1
        yield line, target


def _is_external(target: str) -> bool:
    return target.startswith("//") or bool(_SCHEME_RE.match(target))


def _display(path: pathlib.Path, root: pathlib.Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _inside(path: pathlib.Path, root: pathlib.Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def check_paths(
    root: pathlib.Path,
    paths: list[pathlib.Path] | None = None,
) -> tuple[list[str], int, int]:
    root = root.resolve()
    requested = paths if paths is not None else [root / name for name in DEFAULT_PATHS]

    files: list[pathlib.Path] = []
    seen: set[pathlib.Path] = set()
    errors: list[str] = []
    for raw in requested:
        path = raw if raw.is_absolute() else root / raw
        if not path.exists():
            errors.append(f"{_display(path, root)}: path does not exist")
            continue
        candidates = (
            sorted(p for p in path.rglob("*") if p.suffix.lower() in (".md", ".ipynb"))
            if path.is_dir()
            else [path]
        )
        for candidate in candidates:
            if not candidate.is_file() or candidate.suffix.lower() not in (".md", ".ipynb"):
                continue
            resolved = candidate.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            files.append(candidate)

    checked = 0
    anchor_cache: dict[pathlib.Path, set[str]] = {}
    for source in files:
        display = _display(source, root)
        try:
            text = _document_text(source)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{display}: cannot read document: {exc}")
            continue
        local_anchors: set[str] | None = None
        for line, target in _iter_links(text):
            if target.startswith("#"):
                checked += 1
                if local_anchors is None:
                    local_anchors = _heading_anchors(text)
                anchor = urllib.parse.unquote(target[1:])
                if anchor not in local_anchors:
                    errors.append(f"{display}:{line}: missing anchor #{anchor}")
                continue
            if _is_external(target):
                continue

            parsed = urllib.parse.urlsplit(target)
            local_path = urllib.parse.unquote(parsed.path)
            if not local_path:
                continue
            checked += 1
            if local_path.startswith("/"):
                target_path = (root / local_path.lstrip("/")).resolve()
            else:
                target_path = (source.parent / local_path).resolve()
            if not target_path.exists():
                errors.append(f"{display}:{line}: missing link target: {target}")
                continue
            if not _inside(target_path, root):
                errors.append(f"{display}:{line}: link escapes repository: {target}")
                continue

            anchor = urllib.parse.unquote(parsed.fragment)
            if (
                anchor
                and target_path.is_file()
                and target_path.suffix.lower() in (".md", ".ipynb")
            ):
                anchors = anchor_cache.get(target_path)
                if anchors is None:
                    try:
                        anchors = _heading_anchors(_document_text(target_path))
                    except (OSError, ValueError, json.JSONDecodeError) as exc:
                        errors.append(
                            f"{display}:{line}: cannot read anchor target "
                            f"{_display(target_path, root)}: {exc}"
                        )
                        continue
                    anchor_cache[target_path] = anchors
                if anchor not in anchors:
                    errors.append(
                        f"{display}:{line}: missing anchor #{anchor} in "
                        f"{_display(target_path, root)}"
                    )

    return errors, checked, len(files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(ROOT),
        help="repository root (default: parent of this script)",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="optional markdown/notebook files or directories; defaults to READMEs, "
        "CHANGELOG, docs/, notebooks/",
    )
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    paths = [pathlib.Path(item) for item in args.paths] if args.paths else None
    errors, checked, file_count = check_paths(root, paths)
    if errors:
        for error in errors:
            print(f"BROKEN {error}", file=sys.stderr)
        print(
            f"link check failed: {len(errors)} broken, "
            f"{checked} checked in {file_count} files",
            file=sys.stderr,
        )
        return 1
    print(f"link check passed: {checked} links in {file_count} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
