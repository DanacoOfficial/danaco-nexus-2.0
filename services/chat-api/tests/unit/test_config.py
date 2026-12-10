# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/unit/test_config.py
# Responsibility:   Implements test_config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia ze zmiennych środowiska: wartości domyślne, walidacja i odczyt sekretów z plików."""

from pathlib import Path

import pytest

from nexus_chat.config import Settings, SettingsError

BASE = {
    "DANACO_NEXUS_2_ENVIRONMENT": "test",
    "DANACO_NEXUS_2_ISSUER": "https://identity.test.invalid/",
    "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET": "/run/valkey/events.sock",
}


@pytest.fixture
def environ(tmp_path: Path) -> dict[str, str]:
    secret = tmp_path / "database-url"
    secret.write_text("postgresql+psycopg://chat@127.0.0.1/nexus_chat\n", encoding="utf-8")
    return {**BASE, "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE": str(secret)}


def test_defaults_come_from_ports_and_package_metadata(environ: dict[str, str]) -> None:
    settings = Settings.from_environment(environ)
    assert settings.environment == "test"
    assert (settings.api_port, settings.internal_port) == (9350, 9351)
    assert settings.database_url == "postgresql+psycopg://chat@127.0.0.1/nexus_chat"
    assert settings.version
    assert settings.issuer == "https://identity.test.invalid"
    assert settings.jwks_url == "https://identity.test.invalid/.well-known/jwks.json"
    assert settings.event_bus.valkey_socket == "/run/valkey/events.sock"
    assert settings.edit_window_seconds == 900


def test_edit_window_must_be_a_number_of_seconds(environ: dict[str, str]) -> None:
    environ["DANACO_NEXUS_2_CHAT_EDIT_WINDOW_SECONDS"] = "600"
    assert Settings.from_environment(environ).edit_window_seconds == 600
    environ["DANACO_NEXUS_2_CHAT_EDIT_WINDOW_SECONDS"] = "kwadrans"
    with pytest.raises(SettingsError, match="EDIT_WINDOW_SECONDS"):
        Settings.from_environment(environ)


def test_ephemeral_valkey_is_optional(environ: dict[str, str], tmp_path: Path) -> None:
    assert Settings.from_environment(environ).ephemeral is None
    password = tmp_path / "valkey-password"
    password.write_text("tajne\n", encoding="utf-8")
    environ["DANACO_NEXUS_2_CHAT_VALKEY_SOCKET"] = "/run/valkey/cache.sock"
    environ["DANACO_NEXUS_2_CHAT_VALKEY_USERNAME"] = "nexus_chat"
    environ["DANACO_NEXUS_2_CHAT_VALKEY_PASSWORD_FILE"] = str(password)
    ephemeral = Settings.from_environment(environ).ephemeral
    assert ephemeral is not None
    assert ephemeral.valkey_socket == "/run/valkey/cache.sock"
    assert (ephemeral.valkey_username, ephemeral.valkey_password) == ("nexus_chat", "tajne")


def test_explicit_values_override_defaults(environ: dict[str, str]) -> None:
    environ |= {
        "DANACO_NEXUS_2_CHAT_API_PORT": "9400",
        "DANACO_NEXUS_2_CHAT_INTERNAL_PORT": "9401",
        "DANACO_NEXUS_2_CHAT_VERSION": "2.0.1",
    }
    settings = Settings.from_environment(environ)
    assert (settings.api_port, settings.internal_port, settings.version) == (9400, 9401, "2.0.1")


def test_process_environment_is_the_default_source(
    environ: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in environ.items():
        monkeypatch.setenv(name, value)
    assert Settings.from_environment().environment == "test"


def test_missing_variables_are_listed_by_name() -> None:
    with pytest.raises(SettingsError) as raised:
        Settings.from_environment({})
    assert "DANACO_NEXUS_2_ENVIRONMENT" in str(raised.value)
    assert "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE" in str(raised.value)
    assert "DANACO_NEXUS_2_ISSUER" in str(raised.value)


@pytest.mark.parametrize("value", ["abc", "80", "70000"])
def test_port_outside_range_is_rejected(environ: dict[str, str], value: str) -> None:
    environ["DANACO_NEXUS_2_CHAT_API_PORT"] = value
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_CHAT_API_PORT"):
        Settings.from_environment(environ)


def test_equal_ports_are_rejected(environ: dict[str, str]) -> None:
    environ["DANACO_NEXUS_2_CHAT_INTERNAL_PORT"] = "9350"
    with pytest.raises(SettingsError, match="różne porty"):
        Settings.from_environment(environ)


def test_relative_secret_path_is_resolved_from_credentials_directory(
    tmp_path: Path,
) -> None:
    (tmp_path / "url").write_text("postgresql+psycopg://chat@127.0.0.1/db", encoding="utf-8")
    settings = Settings.from_environment(
        {
            **BASE,
            "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE": "url",
            "CREDENTIALS_DIRECTORY": str(tmp_path),
        }
    )
    assert settings.database_url == "postgresql+psycopg://chat@127.0.0.1/db"


def test_empty_secret_file_is_rejected(environ: dict[str, str]) -> None:
    Path(environ["DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE"]).write_text("\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="jest pusty"):
        Settings.from_environment(environ)


def test_unreadable_secret_error_names_variable_but_not_path(tmp_path: Path) -> None:
    missing = tmp_path / "nie-ma-tego-pliku"
    with pytest.raises(SettingsError) as raised:
        Settings.from_environment({**BASE, "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE": str(missing)})
    assert "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE" in str(raised.value)
    assert str(missing) not in str(raised.value)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
