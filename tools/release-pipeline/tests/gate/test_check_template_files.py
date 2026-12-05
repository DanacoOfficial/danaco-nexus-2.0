# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_check_template_files.py
# Responsibility:   Implements test_check_template_files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Pliki szablonu”: w PR liczą się uwagi szablonu wprowadzone przez PR."""

from __future__ import annotations

from .conftest import check_notes, check_result, git


def test_pull_request_is_not_blamed_for_base_template_gaps(
    create_repository, run_checks, monkeypatch
) -> None:
    repo = create_repository({"apps/README.md": "opis\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    (repo / "apps" / "a.txt").write_text("zmiana\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "zmiana")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    assert check_result(run_checks(repo, 2, event="push"), 2) == "red"
    report = run_checks(repo, 2, event="pr")
    assert check_result(report, 2) == "green", check_notes(report, 2)


def test_pull_request_introducing_gap_is_red(create_repository, run_checks, monkeypatch) -> None:
    repo = create_repository({"apps/README.md": "opis\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    (repo / "src").mkdir()
    (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "katalog spoza układu")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    assert check_result(run_checks(repo, 2, event="pr"), 2) == "red"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
