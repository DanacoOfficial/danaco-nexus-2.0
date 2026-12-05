# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_template_match.py
# Responsibility:   Implements test_template_match.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zgodność plików zarządzanych z szablonem: własne ustawienia repozytorium są dozwolone."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.check import check_repository
from nexus_releases.repository.registry import load_registry
from nexus_releases.repository.scaffold import repair_repository
from nexus_releases.repository.template import DEFAULT_TEMPLATE
from nexus_releases.repository.template_match import (
    missing_settings,
    parse_yaml,
    structure_gaps,
)

from .factory import git, skeleton_repository


def _check(directory: Path) -> list[str]:
    tool_versions = load_tool_versions(DEFAULT_TOOL_VERSIONS)
    return check_repository(directory, load_registry(), tool_versions, DEFAULT_TEMPLATE)


def _edit(directory: Path, name: str, old: str, new: str) -> None:
    file = directory / name
    text = file.read_text(encoding="utf-8")
    assert old in text, name
    file.write_text(text.replace(old, new, 1), encoding="utf-8")
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "zmiana")


def test_repository_with_extra_settings_passes(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    _edit(
        directory,
        ".quality-check.toml",
        '[".", "apps", "packages"]',
        '[".", "apps", "packages", "tools"]',
    )
    _edit(
        directory,
        ".quality-check.toml",
        "[quality]",
        '[ignoruj]\nsciezki = ["gen"]\n\n[quality]',
    )
    _edit(
        directory,
        "ruff.toml",
        'extend-select = ["C901", "PLR0915", "I"]',
        'extend-select = ["C901", "PLR0915", "I", "S", "B", "BLE"]',
    )
    _edit(
        directory,
        "ruff.toml",
        "[lint.mccabe]",
        '[lint.per-file-ignores]\n"tests/**" = ["S101"]\n\n[lint.mccabe]',
    )
    _edit(directory, "turbo.json", '"test": {', '"e2e": { "dependsOn": ["build"] },\n    "test": {')
    _edit(
        directory,
        "lefthook.yml",
        "pre-push:",
        "commit-msg:\n  commands:\n    zasady:\n      run: zasady {1}\n\npre-push:",
    )
    assert _check(directory) == []


@pytest.mark.parametrize(
    ("name", "old", "new", "path"),
    [
        (
            ".quality-check.toml",
            "coverage_min = 100.0",
            "coverage_min = 90.0",
            "quality.coverage_min",
        ),
        (".quality-check.toml", "mutation_score_min = 80.0\n", "", "quality.mutation_score_min"),
        (
            ".quality-check.toml",
            '[".", "apps", "packages"]',
            '[".", "apps"]',
            "python.source_roots[2]",
        ),
        ("ruff.toml", "max-complexity = 10", "max-complexity = 20", "lint.mccabe.max-complexity"),
        ("ruff.toml", '"PLR0915", ', "", "lint.extend-select[1]"),
        ("turbo.json", '"typecheck": { "dependsOn": ["^typecheck"] },', "", "tasks.typecheck"),
        (
            "lefthook.yml",
            "run: danaco-quality-check --quality",
            "run: danaco-quality-check --szybko",
            "pre-push.jobs[0]",
        ),
    ],
)
def test_missing_or_changed_template_setting_fails(
    tmp_path: Path, name: str, old: str, new: str, path: str
) -> None:
    directory = skeleton_repository(tmp_path)
    _edit(directory, name, old, new)
    assert _check(directory) == [f"szablon: plik {name} nie zawiera ustawień szablonu: {path}"]


def test_unstructured_file_is_compared_exactly(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    file = directory / "eslint.rules.mjs"
    file.write_text(file.read_text(encoding="utf-8") + "// własna reguła\n", encoding="utf-8")
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "zmiana")
    assert _check(directory) == ["szablon: plik eslint.rules.mjs różni się od szablonu"]


def test_unparsable_structured_file_is_reported(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    _edit(directory, "turbo.json", '"tasks"', '"tasks" ???')
    assert _check(directory) == [
        "szablon: plik turbo.json nie zawiera ustawień szablonu: turbo.json"
    ]


def test_eslint_config_only_needs_size_rules(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "eslint.config.mjs").write_text(
        'import { sizeRules } from "./eslint.rules.mjs";\nexport default [...sizeRules, { rules: {} }];\n',
        encoding="utf-8",
    )
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "zmiana")
    assert _check(directory) == []


def test_repair_keeps_compliant_files_and_restores_drifted_ones(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    _edit(
        directory,
        ".quality-check.toml",
        "[quality]",
        '[ignoruj]\nsciezki = ["gen"]\n\n[quality]',
    )
    _edit(directory, "ruff.toml", "max-complexity = 10", "max-complexity = 20")
    tool_versions = load_tool_versions(DEFAULT_TOOL_VERSIONS)
    changed = repair_repository(directory, load_registry(), tool_versions, DEFAULT_TEMPLATE)
    assert changed == ["ruff.toml"]
    assert "[ignoruj]" in (directory / ".quality-check.toml").read_text(encoding="utf-8")
    assert _check(directory) == []


def test_lists_may_grow_but_not_lose_elements() -> None:
    assert missing_settings({"a": [1, 2]}, {"a": [3, 2, 1], "b": 1}) == []
    assert missing_settings({"a": [1, 2]}, {"a": [1]}) == ["a[1]"]
    assert missing_settings({"a": 1}, {"a": True}) == ["a"]
    assert missing_settings({"a": {"b": 1}}, {"a": 1}) == ["a"]
    assert missing_settings([1], {"a": 1}) == ["."]


def test_yaml_subset_is_parsed() -> None:
    text = '# komentarz\na:\n  jobs:\n    - name: x\n      run: "y z"\n    - plain\nb: 1\n'
    assert parse_yaml(text) == {"a": {"jobs": [{"name": "x", "run": "y z"}, "plain"]}, "b": "1"}
    assert parse_yaml("") == {}
    assert structure_gaps("plik.txt", "a", "b") is None
    assert structure_gaps("x.yml", "a: 1\n", "a: 1\nb: 2\n") == []
    assert structure_gaps("x.yml", "a: 1\n", "  zle\na: 1\n") == ["x.yml"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
