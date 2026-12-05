# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/repository/test_size.py
# Responsibility:   Implements test_size.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rozmiar kodu: limity plików, pliki zbiorcze i rozmiar zmiany."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases.repository.cli import main
from nexus_releases.repository.size import (
    check_file_sizes,
    check_pull_request_size,
    is_code,
    is_test,
    pull_request_code_lines,
)

from .factory import git, skeleton_repository


def _lines(count: int) -> str:
    return "x = 1\n" * count


def _write(directory: Path, name: str, count: int) -> None:
    (directory / name).parent.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(_lines(count), encoding="utf-8")


def test_file_of_400_lines_passes_and_401_fails(tmp_path: Path) -> None:
    _write(tmp_path, "apps/api/ok.py", 400)
    _write(tmp_path, "apps/api/too_long.py", 401)
    assert check_file_sizes(tmp_path, ["apps/api/ok.py", "apps/api/too_long.py"]) == [
        "rozmiar: plik apps/api/too_long.py ma 401 linii (limit 400)"
    ]


def test_test_file_limit_is_600(tmp_path: Path) -> None:
    _write(tmp_path, "apps/api/tests/test_a.py", 600)
    _write(tmp_path, "apps/api/tests/test_b.py", 601)
    names = ["apps/api/tests/test_a.py", "apps/api/tests/test_b.py"]
    assert check_file_sizes(tmp_path, names) == [
        "rozmiar: plik apps/api/tests/test_b.py ma 601 linii (limit 600)"
    ]


@pytest.mark.parametrize("name", ["utils", "helpers", "common", "misc"])
def test_aggregate_file_limit_is_150(tmp_path: Path, name: str) -> None:
    _write(tmp_path, f"apps/api/{name}.py", 151)
    _write(tmp_path, f"packages/a/{name}.ts", 150)
    assert check_file_sizes(tmp_path, [f"apps/api/{name}.py", f"packages/a/{name}.ts"]) == [
        f"rozmiar: plik zbiorczy apps/api/{name}.py ma 151 linii (limit 150)"
    ]


def test_generated_data_and_missing_files_are_ignored(tmp_path: Path) -> None:
    _write(tmp_path, "apps/web/generated/client.ts", 900)
    _write(tmp_path, "apps/web/api.d.ts", 900)
    _write(tmp_path, "openapi/openapi.json", 900)
    names = ["apps/web/generated/client.ts", "apps/web/api.d.ts", "openapi/openapi.json", "x.py"]
    assert check_file_sizes(tmp_path, names) == []


def test_classification() -> None:
    assert is_code("apps/api/main.py") and not is_code("docs/README.md")
    assert is_test("apps/api/tests/test_a.py") and is_test("packages/ui/button.test.tsx")
    assert not is_test("apps/api/main.py")


def _branch(directory: Path, *files: tuple[str, int]) -> None:
    git(directory, "checkout", "-q", "-b", "zmiana")
    for name, count in files:
        _write(directory, name, count)
    git(directory, "add", "-A")
    git(directory, "commit", "-q", "-m", "zmiana")


def test_pull_request_with_400_code_lines_passes_and_401_fails(tmp_path: Path) -> None:
    skeleton_repository(tmp_path)
    _branch(tmp_path, ("apps/api/a.py", 400))
    assert check_pull_request_size(tmp_path, "main") == []
    git(tmp_path, "checkout", "-q", "main")
    git(tmp_path, "branch", "-q", "-D", "zmiana")
    _branch(tmp_path, ("apps/api/a.py", 401))
    assert check_pull_request_size(tmp_path, "main") == [
        "rozmiar PR: 401 zmienionych linii kodu (limit 400)"
    ]


def test_tests_and_lock_files_do_not_count_in_pull_request(tmp_path: Path) -> None:
    skeleton_repository(tmp_path)
    _branch(tmp_path, ("apps/api/tests/test_a.py", 500), ("uv.lock", 300), ("apps/api/a.py", 10))
    base = "main"
    assert check_pull_request_size(tmp_path, base) == []
    assert pull_request_code_lines(tmp_path, "main") == 10


def test_scaffold_files_to_not_count_in_pull_request(tmp_path: Path) -> None:
    skeleton_repository(tmp_path)
    _branch(
        tmp_path,
        ("eslint.rules.mjs", 300),
        ("eslint.config.mjs", 300),
        ("apps/api/eslint.rules.mjs", 50),
        ("apps/api/a.py", 10),
    )
    assert pull_request_code_lines(tmp_path, "main") == 60
    assert check_pull_request_size(tmp_path, "main") == []


def test_unknown_base_is_reported(tmp_path: Path) -> None:
    skeleton_repository(tmp_path)
    assert check_pull_request_size(tmp_path, "origin/main") == [
        "rozmiar PR: nie można ustalić wspólnego przodka z `origin/main`"
    ]


def test_size_command_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    skeleton_repository(tmp_path)
    assert main(["size", "--directory", str(tmp_path)]) == 0
    _branch(tmp_path, ("apps/api/a.py", 401))
    assert main(["size", "--directory", str(tmp_path), "--base", "main"]) == 1
    output = capsys.readouterr().out
    assert "ma 401 linii" in output and "rozmiar PR: 401" in output

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
