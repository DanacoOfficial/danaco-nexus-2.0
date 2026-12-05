# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_check.py
# Responsibility:   Implements test_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola repozytorium: układ katalogów, deklaracja i dryf plików szablonu."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases.errors import UsageError
from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.check import check_layout, check_repository
from nexus_releases.repository.registry import load_registry
from nexus_releases.repository.template import DEFAULT_TEMPLATE

from .factory import git, skeleton_repository

NPMRC = ".npmrc"


def _check(directory: Path) -> list[str]:
    tool_versions = load_tool_versions(DEFAULT_TOOL_VERSIONS)
    return check_repository(directory, load_registry(), tool_versions, DEFAULT_TEMPLATE)


def _commit(directory: Path) -> None:
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "zmiana")


def test_skeleton_repository_is_clean(tmp_path: Path) -> None:
    assert _check(skeleton_repository(tmp_path)) == []


def test_every_registry_entry_yields_a_clean_skeleton(tmp_path: Path) -> None:
    for position, entry in enumerate(load_registry().values()):
        directory = tmp_path / str(position)
        directory.mkdir()
        assert _check(skeleton_repository(directory, entry)) == [], entry.id


def test_edited_managed_file_is_drift(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    npmrc = directory / NPMRC
    npmrc.write_text(npmrc.read_text(encoding="utf-8") + "# ręczna zmiana\n", "utf-8")
    _commit(directory)
    assert _check(directory) == [f"szablon: plik {NPMRC} różni się od szablonu"]


def test_github_actions_are_not_required(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    assert not (directory / ".github").exists()
    assert _check(directory) == []


def test_missing_managed_file_and_index_are_reported(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / ".npmrc").unlink()
    (directory / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    _commit(directory)
    assert _check(directory) == [
        "szablon: brak pliku .npmrc",
        "szablon: pyproject.toml nie ma indeksu `nexus` z rejestru pakietów",
    ]


@pytest.mark.parametrize("name", ["backend", "src", "kontrakty", "services", "scripts"])
def test_forbidden_top_level_directory_is_reported(tmp_path: Path, name: str) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / name).mkdir()
    (directory / name / "main.py").write_text("x = 1\n", encoding="utf-8")
    _commit(directory)
    assert _check(directory) == [
        f"układ: katalog `{name}/` na najwyższym poziomie jest niedozwolony (zał. A.13)"
    ]


def test_layout_directory_without_readme_is_reported() -> None:
    assert check_layout(["apps/README.md", "tests/a.py", ".github/x.yml"]) == [
        "układ: katalog `.github/` na najwyższym poziomie jest niedozwolony (zał. A.13)",
        "układ: katalog `tests/` nie ma README.md",
    ]


def test_declaration_must_match_registry(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    release = directory / "nexus-release.toml"
    text = release.read_text(encoding="utf-8")
    release.write_text(
        text.replace('layer = "foundation"', 'layer = "premium"').replace(
            'repository = "nexus-home"', 'repository = "nexus-inne"'
        ),
        encoding="utf-8",
    )
    findings = _check(directory)
    assert "deklaracja: layer `premium`, rejestr ma `foundation`" in findings
    assert "deklaracja: repository `nexus-inne`, rejestr ma `nexus-home`" in findings


def test_declaration_cannot_drop_free_or_add_foreign_profiles(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    release = directory / "nexus-release.toml"
    text = release.read_text(encoding="utf-8")
    release.write_text(text.replace('["python", "node", "free"]', '["python", "go"]'), "utf-8")
    assert _check(directory) == [
        "deklaracja: profile spoza rejestru: go",
        "deklaracja: brak profilu `free` wymaganego przez rejestr",
    ]


def test_unknown_id_and_missing_declaration(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    release = directory / "nexus-release.toml"
    release.write_text(
        release.read_text("utf-8").replace('id = "identity"', 'id = "inne"'), "utf-8"
    )
    assert _check(directory) == ["deklaracja: id `inne` nie ma wpisu w rejestrze repozytoriów"]
    release.unlink()
    assert _check(directory)[0].startswith("deklaracja: Brak pliku")


def test_source_repository_is_not_checked_for_template_drift(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path, load_registry()["platform"])
    (directory / NPMRC).write_text("registry=http://example.invalid/\n", encoding="utf-8")
    _commit(directory)
    assert _check(directory) == []


def test_directory_without_git_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(UsageError, match="nie jest repozytorium git"):
        _check(tmp_path)


def test_missing_pyproject_reports_missing_index(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "pyproject.toml").unlink()
    _commit(directory)
    assert _check(directory) == [
        "szablon: pyproject.toml nie ma indeksu `nexus` z rejestru pakietów"
    ]


def test_repository_without_python_profile_has_no_python_files(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path, load_registry()["design"])
    for name in ("pyproject.toml", ".python-version", "ruff.toml"):
        assert not (directory / name).exists(), name
    assert _check(directory) == []


def test_eslint_config_js_shadowing_template_config_is_reported(tmp_path: Path) -> None:
    directory = skeleton_repository(tmp_path)
    (directory / "eslint.config.js").write_text("export default [];\n", encoding="utf-8")
    _commit(directory)
    assert _check(directory) == ["szablon: eslint.config.js przesłania eslint.config.mjs"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
