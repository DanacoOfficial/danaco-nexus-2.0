# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_secrets.py
# Responsibility:   Implements test_check_secrets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Sekrety w historii”: gitleaks na całej historii."""

from __future__ import annotations

import secrets
import string
import subprocess
from pathlib import Path

from .conftest import check_notes, check_result, git

ALPHABET = string.ascii_letters + string.digits


def _token() -> str:
    """Token w formacie klucza GitHub budowany w trakcie testu (plik nie zawiera sekretu)."""
    return "ghp_" + "".join(secrets.choice(ALPHABET) for _ in range(36))


def test_clean_repository(create_repository, run_checks) -> None:
    report = run_checks(create_repository({"a.txt": "nic\n"}), 3)
    assert check_result(report, 3) == "green", check_notes(report, 3)


def test_secret_in_file(create_repository, run_checks) -> None:
    repo = create_repository({"config.env": f"GITHUB_TOKEN={_token()}\n"})
    report = run_checks(repo, 3)
    assert check_result(report, 3) == "red"
    assert report.checks[0].counts["findings"] >= 1
    assert "ghp_" not in check_notes(report, 3)


def test_secret_removed_remains_in_history(create_repository, run_checks) -> None:
    repo = create_repository({"config.env": f"GITHUB_TOKEN={_token()}\n"})
    (repo / "config.env").write_text("brak\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "usunięcie")
    assert check_result(run_checks(repo, 3), 3) == "red"


def test_config_with_exception_outside_allowed_rule(create_repository, run_checks) -> None:
    config = (
        '[extend]\nuseDefault = true\n\n[[allowlists]]\ntargetRules = ["github-pat"]\n'
        'paths = ["config.env"]\n'
    )
    repo = create_repository({"billing-gitleaks.toml": config})
    report = run_checks(repo, 3)
    assert check_result(report, 3) == "red"
    assert "spoza reguły" in check_notes(report, 3)


def test_config_allowed(create_repository, run_checks) -> None:
    config = (
        '[extend]\nuseDefault = true\n\n[[allowlists]]\ntargetRules = ["generic-api-key"]\n'
        'paths = ["docs/.*"]\n'
    )
    report = run_checks(create_repository({"billing-gitleaks.toml": config}), 3)
    assert check_result(report, 3) == "green", check_notes(report, 3)


def test_config_without_default_rules_and_with_global_list(create_repository, run_checks) -> None:
    repo = create_repository({"billing-gitleaks.toml": '[allowlist]\npaths = ["x"]\n'})
    report = run_checks(repo, 3)
    assert "useDefault" in check_notes(report, 3)
    assert "[allowlist]" in check_notes(report, 3)


def test_shallow_clone_is_rejected_outside_local_mode(
    create_repository, run_checks, tmp_path: Path
) -> None:
    source = create_repository({"a.txt": "1\n"})
    (source / "b.txt").write_text("2\n", encoding="utf-8")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "second")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{source}", str(clone)],
        check=True,
    )
    assert "płytki klon" in check_notes(run_checks(clone, 3), 3)
    assert "płytki klon" not in check_notes(run_checks(clone, 3, local=True), 3)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
