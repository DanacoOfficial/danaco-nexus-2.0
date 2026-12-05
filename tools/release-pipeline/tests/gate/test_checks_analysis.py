# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_checks_analysis.py
# Responsibility:   Implements test_checks_analysis.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Analiza statyczna bezpieczeństwa”: semgrep."""

from __future__ import annotations

from pathlib import Path

import pytest

from .conftest import check_notes, check_result

RULE = """\
rules:
  - id: forbidden-eval
    languages: [python]
    severity: ERROR
    message: eval jest zakazane
    pattern: eval(...)
"""


@pytest.fixture
def rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "rules.yaml"
    file.write_text(RULE, encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS", str(file))


def test_semgrep_clean_code(create_repository, run_checks, rules) -> None:
    report = run_checks(create_repository({"a.py": "print(1)\n"}, ["python"]), 7)
    assert check_result(report, 7) == "green", check_notes(report, 7)


def test_semgrep_result_error(create_repository, run_checks, rules) -> None:
    report = run_checks(create_repository({"a.py": "eval('1')\n"}, ["python"]), 7)
    assert check_result(report, 7) == "red"
    assert "forbidden-eval" in check_notes(report, 7)


def test_semgrep_missing_config_is_red(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS", "/nie/ma/takiego/pliku.yaml")
    report = run_checks(create_repository({"a.py": "print(1)\n"}, ["python"]), 7)
    assert check_result(report, 7) == "red"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
