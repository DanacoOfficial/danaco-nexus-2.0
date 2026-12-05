# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_component_in_subdirectory.py
# Responsibility:   Implements test_component_in_subdirectory.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Składnik w podkatalogu repozytorium wspólnego: kontrola jakości ocenia tylko pliki składnika."""

from __future__ import annotations

from pathlib import Path

import pytest

from .conftest import check_notes, check_result, git, release

COMPONENT = Path("platform") / "sample"
LAYOUT_README = {f"{name}/README.md": "opis\n" for name in ("apps", "tests", "migrations")}


def _lines(count: int) -> str:
    return "x = 1\n" * count


def _write(directory: Path, files: dict[str, str]) -> None:
    for name, content in files.items():
        file = directory / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")


def _commit(repository: Path, message: str) -> None:
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", message)


@pytest.fixture
def shared_repository(tmp_path: Path, monkeypatch) -> Path:
    """Repozytorium z dwoma składnikami; zwraca katalog składnika `platform/sample`."""
    repository = tmp_path / "shared"
    component = repository / COMPONENT
    component.mkdir(parents=True)
    _write(component, {"nexus-release.toml": release(["shell"])} | LAYOUT_README)
    _write(repository / "products" / "other", {"README.md": "opis\n"})
    git(repository, "init", "-q", "-b", "main")
    _commit(repository, "stan początkowy")
    git(repository, "update-ref", "refs/remotes/origin/main", "main")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    return component


def test_pull_request_size_counts_only_component(shared_repository, run_checks) -> None:
    repository = shared_repository.parents[1]
    _write(repository / "products" / "other", {"apps/big.py": _lines(450)})
    _write(shared_repository, {"apps/api/a.py": _lines(10)})
    _commit(repository, "zmiana w dwóch składnikach")
    report = run_checks(shared_repository, 32, event="pr")
    assert check_result(report, 32) == "green", check_notes(report, 32)


def test_pull_request_file_size_uses_component_paths(shared_repository, run_checks) -> None:
    _write(shared_repository, {"apps/api/a.py": _lines(401)})
    _commit(shared_repository.parents[1], "duży plik składnika")
    report = run_checks(shared_repository, 32, event="pr")
    assert check_result(report, 32) == "red"
    assert "apps/api/a.py ma 401 linii" in check_notes(report, 32)


def test_pull_request_migration_of_component_is_checked(shared_repository, run_checks) -> None:
    _write(shared_repository, {"migrations/0001_a.sql": "-- phase: expand\nDROP TABLE a;\n"})
    _commit(shared_repository.parents[1], "migracja niedodająca")
    report = run_checks(shared_repository, 20, event="pr")
    assert check_result(report, 20) == "red"
    assert "migrations/0001_a.sql" in check_notes(report, 20)


def test_pull_request_is_not_blamed_for_base_template_gaps(shared_repository, run_checks) -> None:
    _write(shared_repository, {"apps/a.txt": "zmiana\n"})
    _commit(shared_repository.parents[1], "zmiana")
    assert check_result(run_checks(shared_repository, 2, event="push"), 2) == "red"
    report = run_checks(shared_repository, 2, event="pr")
    assert check_result(report, 2) == "green", check_notes(report, 2)


def test_changes_outside_component_do_not_block_gate(shared_repository, run_checks) -> None:
    _write(shared_repository.parents[1] / "products" / "other", {"wip.txt": "w toku\n"})
    report = run_checks(shared_repository, 32, event="push")
    assert check_result(report, 32) == "green", check_notes(report, 32)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
