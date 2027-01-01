"""Documentation link checker (offline tests)."""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _module():
    path = ROOT / "tools" / "check_links.py"
    spec = importlib.util.spec_from_file_location("check_links", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_repository_docs_links_are_valid(capsys):
    module = _module()
    assert module.main(["--root", str(ROOT)]) == 0
    assert "link check passed" in capsys.readouterr().out


def test_detects_missing_file_and_anchor(tmp_path, capsys):
    module = _module()
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "README.md").write_text(
        "# Top\n"
        "\n"
        "- [missing](./missing.md)\n"
        "- [bad anchor](#missing-heading)\n"
        "- [good anchor](#top)\n",
        encoding="utf-8",
    )

    assert module.main(["--root", str(tmp_path), "docs"]) == 1
    captured = capsys.readouterr()
    assert "missing link target: ./missing.md" in captured.err
    assert "missing anchor #missing-heading" in captured.err
    assert "good anchor" not in captured.err


def test_checks_notebook_markdown_and_ignores_code(tmp_path):
    module = _module()
    (tmp_path / "README.md").write_text(
        "# Docs\n"
        "\n"
        "```markdown\n"
        "[ignored](./in-code-block.md)\n"
        "```\n"
        "\n"
        "Inline `[ignored](./in-inline-code.md)` and "
        "[external](https://example.com/x).\n"
        "\n"
        "[image-link ![alt](https://example.com/a.png)](./real.md)\n",
        encoding="utf-8",
    )
    (tmp_path / "real.md").write_text("# Real\n", encoding="utf-8")
    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# Overview\n",
                    "\n",
                    "[broken](./notebook-missing.md)\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "source": ["print('](code-ignored.md)')\n"],
                "outputs": [],
                "execution_count": None,
            },
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (tmp_path / "overview.ipynb").write_text(
        json.dumps(notebook), encoding="utf-8"
    )

    errors, checked, file_count = module.check_paths(
        tmp_path, [pathlib.Path("README.md"), pathlib.Path("overview.ipynb")]
    )
    assert file_count == 2
    assert checked == 2
    assert errors == [
        "overview.ipynb:3: missing link target: ./notebook-missing.md"
    ]
