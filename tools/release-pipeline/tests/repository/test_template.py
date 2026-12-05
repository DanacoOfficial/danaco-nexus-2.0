# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_template.py
# Responsibility:   Implements test_template.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Szkielet repozytorium: renderowanie szablonu dla wszystkich wpisów rejestru."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from nexus_releases.errors import UsageError
from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_release, load_tool_versions
from nexus_releases.repository.registry import load_registry
from nexus_releases.repository.template import (
    DEFAULT_TEMPLATE,
    MANAGED_FILES,
    PYTHON_FILES,
    managed_files,
    render,
    skeleton_files,
    variables,
)

LAYOUT = ("apps", "packages", "openapi", "contracts", "migrations", "extensions", "config")
LAYOUT += ("tests", "tools", "deploy", "docs")


def _render(identifier: str) -> dict[str, str]:
    entry = load_registry()[identifier]
    values = variables(entry, load_tool_versions(DEFAULT_TOOL_VERSIONS))
    return render(DEFAULT_TEMPLATE, values)


def test_every_repository_renders_without_leftover_placeholders() -> None:
    for identifier in load_registry():
        for name, text in _render(identifier).items():
            assert "{%" not in text, f"{identifier}/{name}"


def test_layout_directories_have_a_readme_with_standard_sections() -> None:
    files = _render("identity")
    for directory in LAYOUT:
        readme = files[f"{directory}/README.md"]
        for section in ("## Cel", "## Kto korzysta", "## Wykaz", "## Sprzątanie"):
            assert section in readme, f"{directory}: {section}"


def test_versions_come_from_tool_versions() -> None:
    files = _render("platform")
    versions = load_tool_versions(DEFAULT_TOOL_VERSIONS)
    assert files[".python-version"] == "3.12\n"
    assert files[".nvmrc"] == f"{versions['node']['version']}\n"
    assert json.loads(files["package.json"])["engines"]["node"] == versions["node"]["engines"]
    project = tomllib.loads(files["pyproject.toml"])["project"]
    assert project["requires-python"] == versions["python"]["requires_python"]


def test_release_declaration_loads_and_matches_registry(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(_render("mail")["nexus-release.toml"], "utf-8")
    release = load_release(tmp_path)
    entry = load_registry()["mail"]
    assert (release["id"], release["layer"]) == ("mail", "free")
    assert tuple(release["kinds"]) == entry.kinds
    assert tuple(release["profiles"]) == entry.profiles


def test_skeleton_has_no_github_actions() -> None:
    for identifier in load_registry():
        assert not [name for name in _render(identifier) if name.startswith(".github/")]


def test_managed_files_are_rendered() -> None:
    assert set(MANAGED_FILES) <= set(_render("home"))


def test_unknown_placeholder_and_missing_template_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "a.tmpl").write_text("x {%unknown%}", "utf-8")
    with pytest.raises(UsageError, match="nieznana zmienna"):
        render(tmp_path, {})
    with pytest.raises(UsageError, match="Brak katalogu szablonu"):
        render(tmp_path / "brak", {})


def test_python_files_only_for_python_profile() -> None:
    registry = load_registry()
    design, chat = registry["design"], registry["chat"]
    assert not set(PYTHON_FILES) & set(skeleton_files(design, _render("design")))
    assert set(PYTHON_FILES) <= set(skeleton_files(chat, _render("chat")))
    assert "ruff.toml" not in managed_files(design)
    assert managed_files(chat) == MANAGED_FILES


def test_turbo_does_not_write_agent_guidance() -> None:
    assert json.loads(_render("chat")["turbo.json"])["agentGuidance"] is False

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
