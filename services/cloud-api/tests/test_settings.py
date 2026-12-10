# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_settings.py
# Responsibility:   Implements test_settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import base64
from pathlib import Path

import pytest

from nexus_cloud import ports
from nexus_cloud.settings import Settings, SettingsError

SOCKET = "/run/valkey.sock"


def minimal(tmp_path: Path) -> dict[str, str]:
    url_file = tmp_path / "database-url"
    url_file.write_text("postgresql+psycopg://nexus_cloud@/nexus_cloud\n", encoding="utf-8")
    admin_file = tmp_path / "nextcloud-admin-password"
    admin_file.write_text("admin-secret\n", encoding="utf-8")
    key_file = tmp_path / "account-key"
    key_file.write_text(base64.b64encode(bytes(range(32))).decode() + "\n", encoding="utf-8")
    return {
        "DANACO_NEXUS_2_ENVIRONMENT": "produkcja",
        "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET": SOCKET,
        "DANACO_NEXUS_2_ISSUER": "https://identity.example/",
        "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE": str(url_file),
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL": "http://127.0.0.1:9292/",
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_USER": "nexus-cloud-admin",
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_PASSWORD_FILE": str(admin_file),
        "DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE": str(key_file),
        "DANACO_NEXUS_2_CLOUD_CLAMD_SOCKET": "/run/clamd.sock",
        "DANACO_NEXUS_2_CLOUD_VERSION": "1.2.3",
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
    assert settings.nextcloud_admin.user == "nexus-cloud-admin"
    assert settings.nextcloud_admin.password == "admin-secret"  # noqa: S105 - wartość testowa
    assert settings.account_key == bytes(range(32))
    assert "account_key" not in repr(settings)


@pytest.mark.parametrize("content", ["not base64!", base64.b64encode(bytes(16)).decode()])
def test_account_key_must_be_32_bytes_of_base64(tmp_path: Path, content: str) -> None:
    environment = minimal(tmp_path)
    Path(environment["DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE"]).write_text(content, "utf-8")
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE"):
        Settings.from_environment(environment)


def test_all_missing_variables_are_reported_together() -> None:
    with pytest.raises(SettingsError) as error:
        Settings.from_environment({})
    message = str(error.value)
    for name in (
        "DANACO_NEXUS_2_ENVIRONMENT",
        "DANACO_NEXUS_2_ISSUER",
        "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE",
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_USER",
        "DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_PASSWORD_FILE",
        "DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE",
    ):
        assert name in message


def test_relative_secret_path_is_resolved_from_credentials_directory(tmp_path: Path) -> None:
    environment = minimal(tmp_path)
    (tmp_path / "credentials").mkdir()
    (tmp_path / "credentials" / "database-url").write_text("postgresql+psycopg://x@/y", "utf-8")
    environment["DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE"] = "database-url"
    environment["CREDENTIALS_DIRECTORY"] = str(tmp_path / "credentials")
    assert Settings.from_environment(environment).database_url == "postgresql+psycopg://x@/y"


def test_unreadable_secret_error_names_variable_not_path(tmp_path: Path) -> None:
    environment = minimal(tmp_path)
    environment["DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE"] = str(tmp_path / "missing")
    with pytest.raises(SettingsError) as error:
        Settings.from_environment(environment)
    assert "DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE" in str(error.value)
    assert str(tmp_path) not in str(error.value)


@pytest.mark.parametrize("value", ["80", "abc", "70000"])
def test_port_outside_range_is_rejected(tmp_path: Path, value: str) -> None:
    environment = {**minimal(tmp_path), "DANACO_NEXUS_2_CLOUD_API_PORT": value}
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_CLOUD_API_PORT"):
        Settings.from_environment(environment)


def test_unknown_environment_is_rejected(tmp_path: Path) -> None:
    environment = {**minimal(tmp_path), "DANACO_NEXUS_2_ENVIRONMENT": "nieznane"}
    with pytest.raises(SettingsError, match="nieznane środowisko"):
        Settings.from_environment(environment)


def test_probe_user_requires_password_file(tmp_path: Path) -> None:
    environment = {**minimal(tmp_path), "DANACO_NEXUS_2_CLOUD_PROBE_USER": "probe"}
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_CLOUD_PROBE_PASSWORD_FILE"):
        Settings.from_environment(environment)


def test_explicit_valid_ports_are_used(tmp_path: Path) -> None:
    environment = {
        **minimal(tmp_path),
        "DANACO_NEXUS_2_CLOUD_API_PORT": "9295",
        "DANACO_NEXUS_2_CLOUD_INTERNAL_PORT": "9296",
    }
    settings = Settings.from_environment(environment)
    assert (settings.api_port, settings.internal_port) == (9295, 9296)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
