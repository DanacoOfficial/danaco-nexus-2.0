# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Wiersz poleceń `artifact build` i `accept`."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases import release_cli
from nexus_releases.cli import main

from .conftest import Environment


def test_accept_all_with_empty_inbox_succeeds_silently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "releases" / "incoming" / "ready").mkdir(parents=True)
    monkeypatch.setenv("NEXUS_RELEASES_DIR", str(tmp_path / "releases"))
    monkeypatch.setenv("NEXUS_LOCKS_DIR", str(tmp_path / "locks"))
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
    monkeypatch.setenv("NEXUS_RELEASES_DIR", str(environment.releases))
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


def test_default_paths_point_at_the_server_layout() -> None:
    assert release_cli.DEFAULT_RELEASES == Path(
        "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania"
    )
    assert release_cli.PUBLIC_KEY.name == "release-signing.pub"
