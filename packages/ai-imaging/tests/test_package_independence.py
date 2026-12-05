# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-imaging/tests/test_package_independence.py
# Responsibility:   Implements test_package_independence.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Pakiet nie importuje modułów studio i działa samodzielnie."""

import ast
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src" / "nexus_imaging"
ISOLATION_CHECK = (
    "import sys, nexus_imaging; "
    "sys.exit(any(name.startswith('nexus_studio') for name in sys.modules))"
)


def test_package_imports_without_other_modules() -> None:
    result = subprocess.run([sys.executable, "-c", ISOLATION_CHECK], check=False)
    assert result.returncode == 0


def test_sources_do_not_import_studio_modules() -> None:
    offenders = []
    for path in SOURCE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders += [f"{path.name}: {n}" for n in names if n.startswith("nexus_studio")]
    assert offenders == []


def test_package_declares_no_studio_dependency() -> None:
    pyproject = (SOURCE.parents[1] / "pyproject.toml").read_text()
    assert "nexus-studio" not in pyproject

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
