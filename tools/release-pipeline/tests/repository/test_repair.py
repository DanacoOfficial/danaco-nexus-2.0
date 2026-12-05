# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_repair.py
# Responsibility:   Implements test_repair.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`repository check --fix`: dogrywanie nowych plików szkieletu do repozytoriów założonych wcześniej."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_releases.cli import main
from nexus_releases.errors import UsageError
from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.registry import load_registry
from nexus_releases.repository.scaffold import repair_repository
from nexus_releases.repository.template import DEFAULT_TEMPLATE, MANAGED_FILES

from .factory import skeleton_repository

NEW_MANAGED = (".quality-check.toml", "lefthook.yml", "turbo.json", "ruff.toml", "eslint.rules.mjs")
LEGACY_PACKAGE = '{"name": "nexus-identity", "private": true}\n'
LEGACY_ESLINT = 'export default [{ rules: { "no-unused-vars": "error" } }];\n'


def _legacy(directory: Path) -> Path:
    """Repozytorium w stanie sprzed kroku „Szybka pętla i standard kodu w szkielecie”: bez nowych plików i bez zadań w package.json."""
    skeleton_repository(directory)
    for name in NEW_MANAGED:
        (directory / name).unlink()
    (directory / "package.json").write_text(LEGACY_PACKAGE, encoding="utf-8")
    (directory / "eslint.config.mjs").write_text(LEGACY_ESLINT, encoding="utf-8")
    return directory


def _fix(directory: Path, *extra: str) -> int:
    return main(["repository", "check", "--directory", str(directory), "--fix", *extra])


def test_legacy_repository_has_findings_before_repair(tmp_path: Path, capsys) -> None:
    directory = _legacy(tmp_path)
    assert main(["repository", "check", "--directory", str(directory)]) == 1
    output = capsys.readouterr().out
    assert all(f"szablon: brak pliku {name}" in output for name in NEW_MANAGED)
    assert "package.json bez scripts.build" in output
    assert "eslint.config.mjs nie włącza reguł rozmiaru" in output


def test_repair_makes_legacy_repository_clean(tmp_path: Path, capsys) -> None:
    directory = _legacy(tmp_path)
    assert _fix(directory) == 0
    output = capsys.readouterr().out
    assert all(f"naprawiono: {name}" in output for name in NEW_MANAGED)
    assert "zgodne ze szkieletem" in output
    assert main(["repository", "check", "--directory", str(directory)]) == 0


def test_repair_keeps_existing_package_values(tmp_path: Path) -> None:
    directory = _legacy(tmp_path)
    package = json.loads(LEGACY_PACKAGE) | {"scripts": {"build": "tsc"}}
    (directory / "package.json").write_text(json.dumps(package), encoding="utf-8")
    assert _fix(directory) == 0
    merged = json.loads((directory / "package.json").read_text(encoding="utf-8"))
    assert merged["scripts"]["build"] == "tsc"
    assert merged["scripts"]["test"] == "turbo run test"
    assert merged["name"] == "nexus-identity"
    assert (directory / "eslint.config.mjs").read_text(encoding="utf-8").startswith("import {")


def test_repair_of_clean_repository_changes_nothing(tmp_path: Path, capsys) -> None:
    directory = skeleton_repository(tmp_path)
    assert _fix(directory) == 0
    assert "naprawiono" not in capsys.readouterr().out


def test_repair_restores_edited_managed_file(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "lefthook.yml").write_text("pre-commit: {}\n", encoding="utf-8")
    assert _fix(directory) == 0
    assert "danaco-quality-check --quality" in (directory / "lefthook.yml").read_text(
        encoding="utf-8"
    )


def test_repair_writes_missing_package_and_eslint_files(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "package.json").unlink()
    (directory / "eslint.config.mjs").unlink()
    assert _fix(directory) == 0
    assert (directory / "package.json").is_file()
    assert (directory / "eslint.config.mjs").is_file()


def test_repair_rejects_unrecognised_eslint_config(tmp_path: Path) -> None:
    directory = _legacy(tmp_path)
    (directory / "eslint.config.mjs").write_text("module.exports = [];\n", encoding="utf-8")
    with pytest.raises(UsageError, match="dopisz ręcznie"):
        repair_repository(
            directory,
            load_registry(),
            load_tool_versions(DEFAULT_TOOL_VERSIONS),
            DEFAULT_TEMPLATE,
        )


def test_repair_rejects_unknown_id(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "nexus-release.toml").write_text('id = "nieznany"\n', encoding="utf-8")
    with pytest.raises(UsageError):
        repair_repository(
            directory,
            load_registry(),
            load_tool_versions(DEFAULT_TOOL_VERSIONS),
            DEFAULT_TEMPLATE,
        )


def test_new_files_are_managed() -> None:
    assert set(NEW_MANAGED) <= set(MANAGED_FILES)


def test_repair_rejects_eslint_config_js(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "eslint.config.js").write_text("export default [];\n", encoding="utf-8")
    with pytest.raises(UsageError, match="przesłania"):
        repair_repository(
            directory,
            load_registry(),
            load_tool_versions(DEFAULT_TOOL_VERSIONS),
            DEFAULT_TEMPLATE,
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
