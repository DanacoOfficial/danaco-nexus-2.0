# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_process.py
# Responsibility:   Implements test_process.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

import pytest
from nexus_builder_api import process
from nexus_builder_domain.settings import Role
from prometheus_client import generate_latest


def test_missing_configuration_exits_with_configuration_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_BUILDER_ENVIRONMENT", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        process.run(Role.API)
    assert exit_info.value.code == 78
    assert "DANACO_NEXUS_2_BUILDER_ENVIRONMENT" in capsys.readouterr().err


def test_missing_dependency_url_exits_with_configuration_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    for name, value in {
        "DANACO_NEXUS_2_BUILDER_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_BUILDER_BLOB_STORE_PATH": str(tmp_path),
        "DANACO_NEXUS_2_BUILDER_WORKER_METRICS_PORT": "19413",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("DANACO_NEXUS_2_BUILDER_DATABASE_URL", raising=False)
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        process.run(Role.WORKER)
    assert exit_info.value.code == 78
    assert "baza danych" in capsys.readouterr().err


def test_dependency_observer_sets_gauge_to_one_or_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for name, value in {
        "DANACO_NEXUS_2_BUILDER_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_BUILDER_BLOB_STORE_PATH": str(tmp_path),
        "DANACO_NEXUS_2_BUILDER_WORKER_METRICS_PORT": "19413",
        "DANACO_NEXUS_2_BUILDER_DATABASE_URL": "postgresql://localhost/test",
        "DANACO_NEXUS_2_BUILDER_VALKEY_URL": "valkey://localhost:6379/0",
    }.items():
        monkeypatch.setenv(name, value)
    _, health, metrics = process._prepare(Role.WORKER)
    assert health.observer is not None
    health.observer("database", True)
    health.observer("valkey", False)
    text = generate_latest(metrics.registry).decode()
    assert 'nexus_builder_dependency_up{dependency="database"} 1.0' in text
    assert 'nexus_builder_dependency_up{dependency="valkey"} 0.0' in text

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
