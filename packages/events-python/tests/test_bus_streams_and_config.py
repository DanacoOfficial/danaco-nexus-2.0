# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_streams_and_config.py
# Responsibility:   Implements test_bus_streams_and_config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_events.config import EventBusSettings, SettingsError, consumer_name
from nexus_events.streams import (
    UnknownEnvironmentError,
    dead_stream_name,
    dedup_key,
    key_prefix,
    stream_name,
)


@pytest.mark.parametrize(
    ("environment", "prefix"), [("produkcja", ""), ("test", "test:"), ("przedsionek", "staging:")]
)
def test_prefiks_srodowiska(environment: str, prefix: str) -> None:
    assert stream_name(environment, "cloud") == f"{prefix}nexus:events:cloud"
    assert dead_stream_name(environment, "search.indexer") == (
        f"{prefix}nexus:events:dead:search.indexer"
    )
    assert dedup_key(environment, "g", "abc") == f"{prefix}nexus:dedup:g:abc"


def test_nieznane_srodowisko_jest_odrzucone() -> None:
    with pytest.raises(UnknownEnvironmentError):
        key_prefix("beta")
    with pytest.raises(UnknownEnvironmentError):
        EventBusSettings(environment="beta", valkey_socket="/x")


def test_ustawienia_ze_srodowiska_czytaja_haslo_tylko_z_pliku(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    password_file = tmp_path / "valkey-password"
    password_file.write_text("tajne\n", encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_ENVIRONMENT", "test")
    monkeypatch.setenv("DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET", "/run/x.sock")
    monkeypatch.setenv("DANACO_NEXUS_2_EVENTS_VALKEY_USER", "nexus_cloud_test")
    monkeypatch.setenv("DANACO_NEXUS_2_EVENTS_VALKEY_PASSWORD_FILE", str(password_file))
    settings = EventBusSettings.from_environment()
    assert (settings.environment, settings.valkey_username) == ("test", "nexus_cloud_test")
    assert settings.valkey_password == "tajne"


def test_brak_zmiennych_srodowiska_daje_czytelny_blad(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_ENVIRONMENT", raising=False)
    monkeypatch.delenv("DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET", raising=False)
    with pytest.raises(SettingsError, match="DANACO_NEXUS_2_ENVIRONMENT"):
        EventBusSettings.from_environment()


def test_nazwa_konsumenta_to_host_i_pid() -> None:
    host, _, pid = consumer_name().rpartition("-")
    assert host
    assert pid.isdigit()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
