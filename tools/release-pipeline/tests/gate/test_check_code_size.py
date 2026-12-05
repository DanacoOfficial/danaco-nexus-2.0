# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_code_size.py
# Responsibility:   Implements test_check_code_size.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Układ i rozmiar kodu”: układ i rozmiar kodu, rozmiar PR, granice warstw."""

from __future__ import annotations

import pytest

from .conftest import check_notes, check_result, git

LAYOUT_README = {f"{name}/README.md": "opis\n" for name in ("apps", "tests")}


def _lines(count: int) -> str:
    return "x = 1\n" * count


def test_small_files_pass(create_repository, run_checks) -> None:
    repo = create_repository(LAYOUT_README | {"apps/api/a.py": _lines(400)})
    report = run_checks(repo, 32, local=True)
    assert check_result(report, 32) == "green", check_notes(report, 32)


def test_file_of_401_lines_fails(create_repository, run_checks) -> None:
    repo = create_repository(LAYOUT_README | {"apps/api/a.py": _lines(401)})
    report = run_checks(repo, 32, local=True)
    assert check_result(report, 32) == "red"
    assert "apps/api/a.py ma 401 linii" in check_notes(report, 32)


def test_forbidden_top_level_directory_fails(create_repository, run_checks) -> None:
    repo = create_repository(LAYOUT_README | {"src/a.py": "x = 1\n"})
    report = run_checks(repo, 32, local=True)
    assert "katalog `src/` na najwyższym poziomie jest niedozwolony" in check_notes(report, 32)


@pytest.mark.parametrize(("lines", "result"), [(400, "green"), (401, "red")])
def test_pull_request_size_limit(
    create_repository, run_checks, monkeypatch, lines: int, result: str
) -> None:
    repo = create_repository(LAYOUT_README)
    git(repo, "checkout", "-q", "-b", "zmiana")
    (repo / "apps" / "api").mkdir()
    (repo / "apps" / "api" / "a.py").write_text(_lines(lines), encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "zmiana")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    report = run_checks(repo, 32, event="pr")
    assert check_result(report, 32) == result, check_notes(report, 32)
    if result == "red":
        assert "rozmiar PR: 401 zmienionych linii kodu" in check_notes(report, 32)


def test_missing_base_is_warning_locally_and_failure_in_ci(
    create_repository, run_checks, monkeypatch
) -> None:
    monkeypatch.delenv("GITHUB_BASE_REF", raising=False)
    repo = create_repository(LAYOUT_README)
    assert check_result(run_checks(repo, 32, event="pr", local=True), 32) == "green"
    assert check_result(run_checks(repo, 32, event="pr"), 32) == "red"


def test_push_does_not_measure_pull_request(create_repository, run_checks) -> None:
    repo = create_repository(LAYOUT_README)
    assert check_result(run_checks(repo, 32, event="push"), 32) == "green"


def test_import_contract_violation_fails(create_repository, run_checks) -> None:
    contract = (
        "[importlinter]\nroot_package = api\n\n[importlinter:contract:layers]\n"
        "name = warstwy\ntype = layers\nlayers =\n    api.routes\n    api.repository\n"
    )
    files = LAYOUT_README | {
        ".importlinter": contract,
        "apps/api/api/__init__.py": "",
        "apps/api/api/repository.py": "from api import routes\n",
        "apps/api/api/routes.py": "x = 1\n",
    }
    report = run_checks(create_repository(files, ["python"]), 32, local=True)
    assert check_result(report, 32) == "red"
    assert "granice warstw" in check_notes(report, 32)


def test_pull_request_measures_only_its_files(create_repository, run_checks, monkeypatch) -> None:
    repo = create_repository(LAYOUT_README | {"apps/api/old.py": _lines(450)})
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    (repo / "apps" / "api" / "new.py").write_text(_lines(10), encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "zmiana")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    report = run_checks(repo, 32, event="pr")
    assert check_result(report, 32) == "green", check_notes(report, 32)
    assert check_result(run_checks(repo, 32, event="push"), 32) == "red"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
