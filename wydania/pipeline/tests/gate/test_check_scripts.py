"""Kontrola „Skrypty powłoki”: shellcheck, także dla skryptów bez rozszerzenia."""

from __future__ import annotations

from .conftest import check_notes, check_result

BAD_SCRIPT = "#!/bin/bash\necho $1\n"
VALID_SCRIPT = '#!/bin/bash\necho "$1"\n'


def test_valid_scripts(create_repository, run_checks) -> None:
    repo = create_repository({"a.sh": VALID_SCRIPT, "bin/tool": VALID_SCRIPT})
    report = run_checks(repo, 14)
    assert check_result(report, 14) == "green", check_notes(report, 14)
    assert report.checks[0].counts["scripts"] == 2


def test_extensionless_script_with_error(create_repository, run_checks) -> None:
    repo = create_repository({"bin/tool": BAD_SCRIPT})
    report = run_checks(repo, 14)
    assert check_result(report, 14) == "red"
    assert "SC2086" in check_notes(report, 14)
    assert report.checks[0].counts["diagnostics"] == 1


def test_sh_script_with_error(create_repository, run_checks) -> None:
    report = run_checks(create_repository({"a.sh": BAD_SCRIPT}), 14)
    assert check_result(report, 14) == "red"


def test_files_other_languages_are_skipped(create_repository, run_checks) -> None:
    files = {"tool.py": "#!/usr/bin/env python3\nprint(1)\n", "Makefile": "all:\n"}
    report = run_checks(create_repository(files), 14)
    assert check_result(report, 14) == "green"
    assert report.checks[0].counts["scripts"] == 0


def test_shebang_env_bash_is_recognized(create_repository, run_checks) -> None:
    repo = create_repository({"narz": "#!/usr/bin/env bash\necho $1\n"})
    assert check_result(run_checks(repo, 14), 14) == "red"
