# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki skrzynki przyjęć rejestru: treść, warunek niepustej skrzynki, zapis (krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”)."""

from __future__ import annotations

import configparser
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from server.pipeline import registry_units as units


def _parse(content: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read_string(content)
    return parser


def _shell_command(content: str, key: str) -> str:
    line = next(w for w in content.splitlines() if w.startswith(f"{key}="))
    return re.search(r"-c '(.*)'", line).group(1).replace("$$", "$")


def test_path_watches_ready_and_starts_intake_service() -> None:
    path_unit = _parse(units.render_path())["Path"]
    assert (
        path_unit["DirectoryNotEmpty"]
        == "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/ready"
    )
    assert path_unit["Unit"] == units.INTAKE_SERVICE


def test_intake_service_runs_as_pipeline_account_with_limits() -> None:
    service = _parse(units.render_intake_service())["Service"]
    assert service["Type"] == "oneshot"
    assert service["User"] == "danaco-nexus-pipeline"
    assert service["ExecStart"] == "/usr/local/bin/nexus-releases accept --all"
    assert (service["MemoryHigh"], service["MemoryMax"], service["TasksMax"]) == ("2G", "4G", "512")
    assert "NoNewPrivileges" not in service, "przyjęcie wywołuje sudo (nakładka utrwalenia wersji)"


def test_backup_timer_starts_intake_service_every_quarter_hour() -> None:
    timer = _parse(units.render_intake_timer())["Timer"]
    assert timer["OnCalendar"] == "*:0/15"
    assert timer["Unit"] == units.INTAKE_SERVICE


def test_cleanup_removes_entries_older_than_6_h_through_trash() -> None:
    content = units.render_cleanup_service()
    line = next(w for w in content.splitlines() if w.startswith("ExecStart="))
    assert "-mmin +360" in line
    assert "/danaco-nexus/danaco-programs/bin/rm" in line and "/usr/bin/rm" not in line
    assert "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/work" in line
    assert "ready" not in line
    assert "/danaco-nexus/danaco-trash" in _parse(content)["Service"]["ReadWritePaths"]


def test_every_unit_is_installable_or_a_service() -> None:
    for name, content in units.units().items():
        parser = _parse(content)
        assert name.endswith(".service") or "Install" in parser, name
    assert set(units.ENABLED_UNITS) <= set(units.units())


def _run_condition(inbox: Path) -> subprocess.CompletedProcess[str]:
    script = _shell_command(units.render_intake_service(), "ExecCondition")
    return subprocess.run(
        ["/bin/sh", "-c", script, "sh", str(inbox)], capture_output=True, text=True, check=False
    )


def test_condition_skips_empty_inbox(tmp_path: Path) -> None:
    assert _run_condition(tmp_path).returncode == 1


def test_condition_passes_and_prints_intake_names(tmp_path: Path) -> None:
    (tmp_path / "proba--1").mkdir()
    (tmp_path / "nexus-platform--77").mkdir()
    result = _run_condition(tmp_path)
    assert result.returncode == 0
    assert "przyjęcie do przetworzenia: proba--1" in result.stdout
    assert "przyjęcie do przetworzenia: nexus-platform--77" in result.stdout


def test_pause_only_after_non_success_result() -> None:
    script = _shell_command(units.render_intake_service(), "ExecStopPost").replace(
        "sleep 5", "exit 7"
    )
    success = subprocess.run(
        ["/bin/sh", "-c", script], env={"SERVICE_RESULT": "success"}, check=False
    )
    failure = subprocess.run(
        ["/bin/sh", "-c", script], env={"SERVICE_RESULT": "exit-code"}, check=False
    )
    assert (success.returncode, failure.returncode) == (0, 7)


@pytest.mark.skipif(shutil.which("systemd-analyze") is None, reason="brak systemd-analyze")
def test_units_pass_systemd_analyze_without_syntax_errors(tmp_path: Path) -> None:
    units.install(tmp_path)
    directory = tmp_path / units.UNITS_DIR
    result = subprocess.run(
        ["systemd-analyze", "verify", *map(str, sorted(directory.iterdir()))],
        capture_output=True,
        text=True,
        check=False,
    )
    errors = [
        line
        for line in result.stderr.splitlines()
        if "Failed to" in line or "Unknown" in line or "Invalid" in line or "syntax" in line.lower()
    ]
    assert errors == []


def test_install_writes_0644_and_is_idempotent(tmp_path: Path) -> None:
    assert len(units.install(tmp_path)) == len(units.units())
    file = tmp_path / units.UNITS_DIR / units.INTAKE_SERVICE
    assert stat.S_IMODE(file.stat().st_mode) == 0o644
    assert units.install(tmp_path) == []
