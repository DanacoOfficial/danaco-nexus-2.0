# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_release_cli.py
# Responsibility:   Implements test_release_cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wiersz poleceń `artifact build` i `accept`."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases import environment
from nexus_releases.cli import main

from .conftest import Environment


def test_accept_all_with_empty_inbox_succeeds_silently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "releases" / "incoming" / "ready").mkdir(parents=True)
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_DIR", str(tmp_path / "releases"))
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_LOCKS_DIR", str(tmp_path / "locks"))
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SOURCES_DIR", str(tmp_path / "sources"))
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_SIGNING_KEY", str(tmp_path / "signing.key"))
    monkeypatch.setenv(environment.SIGNING_PASSWORD_VARIABLE, str(tmp_path / "signing.pass"))
    assert main(["accept", "--all"]) == 0
    assert capsys.readouterr().out == ""


def test_accept_requires_a_target() -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["accept"])
    assert exit_info.value.code == 2


def test_artifact_without_build_prints_usage(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["artifact"]) == 2
    assert "artifact build" in capsys.readouterr().err


def test_artifact_build_reports_missing_report_as_error(
    environment: Environment, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANACO_NEXUS_2_RELEASES_DIR", str(environment.releases))
    (environment.repository / "zmiana").write_text("x")
    code = main(
        [
            "artifact",
            "build",
            "--directory",
            str(environment.repository),
            "--report",
            str(environment.root / "brak.json"),
        ]
    )
    assert code == 1
    assert "nie jest czyste" in capsys.readouterr().err


def test_paths_come_from_the_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(environment.RELEASES_VARIABLE, str(tmp_path))
    assert environment.optional_path(environment.RELEASES_VARIABLE) == tmp_path
    monkeypatch.delenv(environment.RELEASES_VARIABLE)
    assert environment.optional_path(environment.RELEASES_VARIABLE) is None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
