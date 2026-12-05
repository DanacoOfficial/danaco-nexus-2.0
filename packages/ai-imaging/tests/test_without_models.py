# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_without_models.py
# Responsibility:   Implements test_without_models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Biblioteka nie używa modeli ani programów serwera."""

import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src" / "nexus_imaging"
FORBIDDEN_MODULES = {
    "onnxruntime",
    "torch",
    "torchvision",
    "ncnn",
    "tensorflow",
    "transformers",
    "rembg",
    "subprocess",
    "multiprocessing",
    "socket",
    "requests",
    "httpx",
    "urllib",
}
FORBIDDEN_CALLS = {"system", "popen", "run", "Popen", "check_output", "spawn", "exec", "eval"}


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_sources_import_no_models_or_process_modules() -> None:
    found = {
        f"{path.name}: {root}"
        for path in SOURCE.glob("*.py")
        for root in _imported_roots(ast.parse(path.read_text()))
        if root in FORBIDDEN_MODULES
    }
    assert found == set()


def test_sources_call_no_programs() -> None:
    found = set()
    for path in SOURCE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                if name in FORBIDDEN_CALLS:
                    found.add(f"{path.name}: {name}")
    assert found == set()


def test_declared_dependencies_contain_no_model_runtime() -> None:
    pyproject = (SOURCE.parents[1] / "pyproject.toml").read_text()
    for name in ("onnxruntime", "torch", "ncnn", "rembg"):
        assert name not in pyproject

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
