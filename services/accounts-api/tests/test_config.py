# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_config.py
# Responsibility:   Implements test_config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu ze zmiennych środowiska i poświadczeń systemd."""

import dataclasses
import os
from pathlib import Path

import pytest

from nexus_identity.config import Role, Settings, SettingsError, read_secret

BASE = {
    "DANACO_NEXUS_2_IDENTITY_ENVIRONMENT": "staging",
    "DANACO_NEXUS_2_IDENTITY_HTTP_PORT": "9215",
    "DANACO_NEXUS_2_IDENTITY_INTERNAL_PORT": "9216",
    "DANACO_NEXUS_2_IDENTITY_VALKEY_URL": "valkey://nexus_identity@127.0.0.1:6380/0",
}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("DANACO_NEXUS_2_IDENTITY_") or name == "CREDENTIALS_DIRECTORY":
            monkeypatch.delenv(name)


def set_environment(monkeypatch: pytest.MonkeyPatch, **overrides: str) -> None:
    for name, value in {**BASE, **overrides}.items():
        monkeypatch.setenv(name, value)


def test_api_settings_read_ports_and_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch)
    settings = Settings.from_environment(Role.API)
    assert (settings.environment, settings.http_port, settings.internal_port) == (
        "staging",
        9215,
        9216,
    )
    assert settings.database_conninfo == ""
    assert settings.log_level == "INFO"
    assert settings.health_refresh_seconds == 10
    assert settings.valkey_password is None


def test_worker_has_no_ports(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch, DANACO_NEXUS_2_IDENTITY_LOG_LEVEL="debug")
    settings = Settings.from_environment(Role.WORKER)
    assert settings.http_port is None and settings.internal_port is None
    assert settings.log_level == "DEBUG"


def test_missing_environment_name_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch)
    monkeypatch.delenv("DANACO_NEXUS_2_IDENTITY_ENVIRONMENT")
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_IDENTITY_ENVIRONMENT"):
        Settings.from_environment(Role.API)


def test_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch, DANACO_NEXUS_2_IDENTITY_ENVIRONMENT="prod")
    with pytest.raises(SettingsError, match="spoza"):
        Settings.from_environment(Role.API)


@pytest.mark.parametrize("port", ["abc", "80", "70000"])
def test_invalid_port_is_rejected(monkeypatch: pytest.MonkeyPatch, port: str) -> None:
    set_environment(monkeypatch, DANACO_NEXUS_2_IDENTITY_HTTP_PORT=port)
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_IDENTITY_HTTP_PORT"):
        Settings.from_environment(Role.API)


def test_secret_prefers_variable_then_credentials_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "valkey-password").write_text("z-pliku\n", encoding="utf-8")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    assert read_secret("DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD", "valkey-password") == "z-pliku"
    monkeypatch.setenv("DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD", "ze-zmiennej")
    value = read_secret("DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD", "valkey-password")
    assert value == "ze-zmiennej"


def test_secret_without_source_is_none(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert read_secret("DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD", "valkey-password") is None
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    assert read_secret("DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD", "valkey-password") is None


@pytest.mark.parametrize(
    ("port", "accepted"),
    [("1023", False), ("1024", True), ("65535", True), ("65536", False)],
)
def test_port_range_boundaries(monkeypatch: pytest.MonkeyPatch, port: str, accepted: bool) -> None:
    set_environment(monkeypatch, DANACO_NEXUS_2_IDENTITY_HTTP_PORT=port)
    if accepted:
        assert Settings.from_environment(Role.API).http_port == int(port)
    else:
        with pytest.raises(SettingsError, match="DANACO_NEXUS_2_IDENTITY_HTTP_PORT"):
            Settings.from_environment(Role.API)


def test_settings_are_immutable(monkeypatch: pytest.MonkeyPatch) -> None:
    set_environment(monkeypatch)
    settings = Settings.from_environment(Role.API)
    with pytest.raises(dataclasses.FrozenInstanceError):
        settings.environment = "test"  # type: ignore[misc]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
