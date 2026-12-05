# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
from nexus_builder_domain.settings import Role, Settings, SettingsError, read_secret

BASE = {
    "NEXUS_BUILDER_ENVIRONMENT": "staging",
    "NEXUS_BUILDER_BLOB_STORE_PATH": "/var/blobs",
    "NEXUS_BUILDER_API_HTTP_PORT": "9415",
    "NEXUS_BUILDER_API_METRICS_PORT": "9416",
    "NEXUS_BUILDER_WORKER_METRICS_PORT": "9413",
}


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for name, value in BASE.items():
        monkeypatch.setenv(name, value)
    for name in ("NEXUS_BUILDER_DATABASE_URL", "NEXUS_BUILDER_VALKEY_URL", "CREDENTIALS_DIRECTORY"):
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def test_api_settings_read_ports_and_defaults(environment: pytest.MonkeyPatch) -> None:
    settings = Settings.from_environment(Role.API)
    assert (settings.http_port, settings.metrics_port) == (9415, 9416)
    assert settings.environment == "staging"
    assert settings.blob_store_path == Path("/var/blobs")
    assert settings.health_refresh_seconds == 10
    assert settings.database_url is None


def test_worker_has_no_http_port(environment: pytest.MonkeyPatch) -> None:
    settings = Settings.from_environment(Role.WORKER)
    assert settings.http_port is None
    assert settings.metrics_port == 9413


def test_missing_variable_is_reported(environment: pytest.MonkeyPatch) -> None:
    environment.delenv("NEXUS_BUILDER_API_HTTP_PORT")
    with pytest.raises(SettingsError, match="NEXUS_BUILDER_API_HTTP_PORT"):
        Settings.from_environment(Role.API)


@pytest.mark.parametrize("value", ["abc", "80", "1023", "65536", "70000"])
def test_invalid_port_is_rejected(environment: pytest.MonkeyPatch, value: str) -> None:
    environment.setenv("NEXUS_BUILDER_API_METRICS_PORT", value)
    with pytest.raises(SettingsError, match="numerem portu"):
        Settings.from_environment(Role.API)


def test_unknown_environment_is_rejected(environment: pytest.MonkeyPatch) -> None:
    environment.setenv("NEXUS_BUILDER_ENVIRONMENT", "preview")
    with pytest.raises(SettingsError, match="NEXUS_BUILDER_ENVIRONMENT"):
        Settings.from_environment(Role.API)


def test_secret_from_variable_has_priority(environment: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "database-url").write_text("z-pliku\n", encoding="utf-8")
    environment.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    environment.setenv("NEXUS_BUILDER_DATABASE_URL", "ze-zmiennej")
    assert read_secret("NEXUS_BUILDER_DATABASE_URL", "database-url") == "ze-zmiennej"


def test_secret_from_credentials_directory(environment: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "database-url").write_text("z-pliku\n", encoding="utf-8")
    environment.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    assert Settings.from_environment(Role.API).database_url == "z-pliku"


def test_missing_secret_is_none(environment: pytest.MonkeyPatch, tmp_path: Path) -> None:
    environment.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    assert read_secret("NEXUS_BUILDER_VALKEY_URL", "valkey-url") is None


@pytest.mark.parametrize("value", ["1024", "65535"])
def test_port_range_limits_are_accepted(environment: pytest.MonkeyPatch, value: str) -> None:
    environment.setenv("NEXUS_BUILDER_API_METRICS_PORT", value)
    assert Settings.from_environment(Role.API).metrics_port == int(value)


def test_settings_are_immutable(environment: pytest.MonkeyPatch) -> None:
    settings = Settings.from_environment(Role.API)
    with pytest.raises(FrozenInstanceError):
        settings.__setattr__("environment", "production")
