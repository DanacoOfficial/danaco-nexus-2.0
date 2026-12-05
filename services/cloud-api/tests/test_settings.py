# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
from pathlib import Path

import pytest

from nexus_cloud import ports
from nexus_cloud.settings import Settings, SettingsError

SOCKET = "/run/valkey.sock"


def minimal(tmp_path: Path) -> dict[str, str]:
    url_file = tmp_path / "database-url"
    url_file.write_text("postgresql+psycopg://nexus_cloud@/nexus_cloud\n", encoding="utf-8")
    return {
        "NEXUS_ENVIRONMENT": "produkcja",
        "NEXUS_EVENTS_VALKEY_SOCKET": SOCKET,
        "NEXUS_ISSUER": "https://identity.example/",
        "NEXUS_CLOUD_DATABASE_URL_FILE": str(url_file),
        "NEXUS_CLOUD_NEXTCLOUD_URL": "http://127.0.0.1:9292/",
        "NEXUS_CLOUD_CLAMD_SOCKET": "/run/clamd.sock",
        "NEXUS_CLOUD_VERSION": "1.2.3",
    }


def test_minimal_environment_gives_defaults(tmp_path: Path) -> None:
    settings = Settings.from_environment(minimal(tmp_path))
    assert settings.api_port == ports.API_PORT
    assert settings.internal_port == ports.INTERNAL_PORT
    assert settings.issuer == "https://identity.example"
    assert settings.jwks_url == "https://identity.example/.well-known/jwks.json"
    assert settings.nextcloud_url == "http://127.0.0.1:9292"
    assert settings.database_url == "postgresql+psycopg://nexus_cloud@/nexus_cloud"
    assert settings.event_bus.valkey_socket == SOCKET
    assert settings.probe_account is None


def test_all_missing_variables_are_reported_together() -> None:
    with pytest.raises(SettingsError) as error:
        Settings.from_environment({})
    message = str(error.value)
    for name in ("NEXUS_ENVIRONMENT", "NEXUS_ISSUER", "NEXUS_CLOUD_DATABASE_URL_FILE"):
        assert name in message


def test_relative_secret_path_is_resolved_from_credentials_directory(tmp_path: Path) -> None:
    environment = minimal(tmp_path)
    (tmp_path / "credentials").mkdir()
    (tmp_path / "credentials" / "database-url").write_text("postgresql+psycopg://x@/y", "utf-8")
    environment["NEXUS_CLOUD_DATABASE_URL_FILE"] = "database-url"
    environment["CREDENTIALS_DIRECTORY"] = str(tmp_path / "credentials")
    assert Settings.from_environment(environment).database_url == "postgresql+psycopg://x@/y"


def test_unreadable_secret_error_names_variable_not_path(tmp_path: Path) -> None:
    environment = minimal(tmp_path)
    environment["NEXUS_CLOUD_DATABASE_URL_FILE"] = str(tmp_path / "missing")
    with pytest.raises(SettingsError) as error:
        Settings.from_environment(environment)
    assert "NEXUS_CLOUD_DATABASE_URL_FILE" in str(error.value)
    assert str(tmp_path) not in str(error.value)


@pytest.mark.parametrize("value", ["80", "abc", "70000"])
def test_port_outside_range_is_rejected(tmp_path: Path, value: str) -> None:
    environment = {**minimal(tmp_path), "NEXUS_CLOUD_API_PORT": value}
    with pytest.raises(SettingsError, match="NEXUS_CLOUD_API_PORT"):
        Settings.from_environment(environment)


def test_unknown_environment_is_rejected(tmp_path: Path) -> None:
    environment = {**minimal(tmp_path), "NEXUS_ENVIRONMENT": "nieznane"}
    with pytest.raises(SettingsError, match="nieznane środowisko"):
        Settings.from_environment(environment)


def test_probe_user_requires_password_file(tmp_path: Path) -> None:
    environment = {**minimal(tmp_path), "NEXUS_CLOUD_PROBE_USER": "probe"}
    with pytest.raises(SettingsError, match="NEXUS_CLOUD_PROBE_PASSWORD_FILE"):
        Settings.from_environment(environment)


def test_explicit_valid_ports_are_used(tmp_path: Path) -> None:
    environment = {
        **minimal(tmp_path),
        "NEXUS_CLOUD_API_PORT": "9295",
        "NEXUS_CLOUD_INTERNAL_PORT": "9296",
    }
    settings = Settings.from_environment(environment)
    assert (settings.api_port, settings.internal_port) == (9295, 9296)
