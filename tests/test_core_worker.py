"""Worker function replacement: indentation and class-qualified targets."""
from __future__ import annotations

import ast

from core.worker import Worker


def _worker(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "mod.py").write_text(
        "class Box:\n"
        "    def value(self):\n"
        "        return 1\n"
        "\n"
        "def helper():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    return Worker(tmp_path, ("src/mod.py",))


def test_replace_method_accepts_indented_model_code(tmp_path):
    worker = _worker(tmp_path)
    new_src = (
        "    def value(self):\n"
        "        x = 2\n"
        "        return x\n"
    )
    worker.replace_function("src/mod.py", "Box.value", new_src)
    text = (tmp_path / "src" / "mod.py").read_text(encoding="utf-8")
    ast.parse(text)
    assert "class Box:\n    def value(self):\n        x = 2\n        return x\n" in text
    assert text.count("def value") == 1


def test_replace_method_by_simple_name_keeps_indent(tmp_path):
    worker = _worker(tmp_path)
    worker.replace_function(
        "src/mod.py", "value",
        "def value(self):\n    return 3\n",
    )
    text = (tmp_path / "src" / "mod.py").read_text(encoding="utf-8")
    ast.parse(text)
    assert "    def value(self):\n        return 3\n" in text


def test_replace_top_level_function_is_not_indented(tmp_path):
    worker = _worker(tmp_path)
    worker.replace_function(
        "src/mod.py", "helper",
        "def helper():\n    return 4\n",
    )
    text = (tmp_path / "src" / "mod.py").read_text(encoding="utf-8")
    ast.parse(text)
    assert "\ndef helper():\n    return 4\n" in text
    assert "    def helper" not in text


def test_dotted_target_rejects_missing_method(tmp_path):
    worker = _worker(tmp_path)
    try:
        worker.replace_function(
            "src/mod.py", "Missing.value",
            "def value(self):\n    return 2\n",
        )
    except ValueError as exc:
        assert "Missing.value" in str(exc)
    else:  # pragma: no cover - fail loudly if behavior regresses
        raise AssertionError("missing dotted target should fail")


def test_replace_module_level_assignment(tmp_path):
    worker = _worker(tmp_path)
    (tmp_path / "src" / "mod.py").write_text(
        "HINT = (\n"
        "    'old'\n"
        ")\n"
        "\n"
        "def helper():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    worker.replace_function(
        "src/mod.py", "HINT",
        "HINT = (\n"
        "    'new'\n"
        "    ' value'\n"
        ")\n",
    )
    text = (tmp_path / "src" / "mod.py").read_text(encoding="utf-8")
    ast.parse(text)
    assert "HINT = (\n    'new'\n    ' value'\n)" in text
    assert "def helper" in text
    assert "old" not in text


def test_replace_class_level_assignment(tmp_path):
    worker = _worker(tmp_path)
    (tmp_path / "src" / "mod.py").write_text(
        "class Box:\n"
        "    VALUE = 1\n"
        "    def value(self):\n"
        "        return self.VALUE\n",
        encoding="utf-8",
    )
    worker.replace_function(
        "src/mod.py", "Box.VALUE",
        "    VALUE = 2\n",
    )
    text = (tmp_path / "src" / "mod.py").read_text(encoding="utf-8")
    ast.parse(text)
    assert "    VALUE = 2\n" in text
    assert "VALUE = 1" not in text


def test_function_target_rejects_bare_assignment(tmp_path):
    worker = _worker(tmp_path)
    try:
        worker.replace_function(
            "src/mod.py", "helper",
            "VALUE = 2\n",
        )
    except ValueError as exc:
        assert "没有" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("def target should not accept a bare assignment")
