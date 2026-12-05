# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_operator_commands.py
# Responsibility:   Implements test_bus_operator_commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import json
import logging
from pathlib import Path

import bus_fixtures
import pytest
from bus_fixtures import ValkeyInstance
from event_samples import FILE_GROUP, file_event
from nexus_events import operator_commands as ops
from nexus_events.cli import main
from nexus_events.connection import connect
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.encoding import encode_for_stream
from nexus_events.envelope import encode_envelope

valkey_instance = bus_fixtures.valkey_instance

STREAM = "nexus:events:cloud"
DEAD = f"nexus:events:dead:{FILE_GROUP}"


def _connection_args(valkey: ValkeyInstance, environment: str = "produkcja") -> list[str]:
    return ["--environment", environment, "--socket", valkey.socket]


def _run(coroutine):
    return asyncio.run(coroutine)


async def _xadd(valkey: ValkeyInstance, stream: str, fields: dict[str, str], env="produkcja"):
    client = connect(valkey.settings(env))
    try:
        return await client.xadd(stream, fields)
    finally:
        await client.aclose()


def _lines(capsys: pytest.CaptureFixture[str]) -> list[dict]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_tail_wypisuje_ostatnie_wpisy_od_najstarszego(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str]
) -> None:
    envelopes = [file_event() for _ in range(3)]
    for envelope in envelopes:
        _run(_xadd(valkey_instance, STREAM, encode_for_stream(envelope)))
    assert main(["tail", STREAM, "--count", "2", *_connection_args(valkey_instance)]) == 0
    lines = _lines(capsys)
    assert [json.loads(line["envelope"])["id"] for line in lines] == [
        e["id"] for e in envelopes[1:]
    ]


def test_tail_dodaje_prefiks_srodowiska(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(
        _xadd(valkey_instance, f"staging:{STREAM}", encode_for_stream(file_event()), "przedsionek")
    )
    args = _connection_args(valkey_instance, "przedsionek")
    assert main(["tail", STREAM, *args]) == 0
    assert len(_lines(capsys)) == 1


async def test_tail_z_follow_zwraca_nowe_wpisy(valkey_instance: ValkeyInstance) -> None:
    client = connect(valkey_instance.settings())
    await client.xadd(STREAM, encode_for_stream(file_event()))
    stream = ops.tail(client, STREAM, count=5, follow=True)
    assert "envelope" in await anext(stream)
    await client.xadd(STREAM, encode_for_stream(file_event()))
    assert "envelope" in await asyncio.wait_for(anext(stream), 10)
    await stream.aclose()
    await client.aclose()


def test_pending_pokazuje_wpisy_niepotwierdzone_grupy(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str]
) -> None:
    async def prepare() -> None:
        async def failing(envelope, session) -> None:
            raise RuntimeError("błąd")

        consumer = Consumer(
            FILE_GROUP, failing, valkey_instance.settings(), config=ConsumerConfig(block_ms=100)
        )
        await consumer.ensure_groups()
        await _xadd(valkey_instance, STREAM, encode_for_stream(file_event()))
        await consumer.read_once()
        await consumer.close()

    _run(prepare())
    assert (
        main(
            [
                "pending",
                "--group",
                FILE_GROUP,
                "--stream",
                STREAM,
                *_connection_args(valkey_instance),
            ]
        )
        == 0
    )
    (report,) = _lines(capsys)
    assert report["summary"]["pending"] == 1
    assert report["entries"][0]["times_delivered"] == 1
    assert main(["pending", "--group", FILE_GROUP, *_connection_args(valkey_instance)]) == 0
    assert any(line["summary"]["pending"] == 1 for line in _lines(capsys))


def test_requeue_przenosi_martwy_wpis_do_strumienia_nadawcy_i_zapisuje_audyt(
    valkey_instance: ValkeyInstance,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    envelope = file_event()
    raw = encode_envelope(envelope).decode()
    dead_id = _run(
        _xadd(valkey_instance, DEAD, {"envelope": raw, "error": "X", "group": FILE_GROUP})
    )
    other = _run(_xadd(valkey_instance, DEAD, {"envelope": raw, "error": "X", "group": FILE_GROUP}))
    caplog.set_level(logging.INFO, logger="nexus_events.audit")
    args = ["requeue", "--group", FILE_GROUP, *_connection_args(valkey_instance)]
    assert main([*args, "--id", dead_id]) == 0
    assert _lines(capsys) == [{"requeued": [dead_id]}]
    assert main(args) == 0
    assert _lines(capsys) == [{"requeued": [other]}]

    async def counts() -> tuple[int, int]:
        client = connect(valkey_instance.settings())
        try:
            return await client.xlen(STREAM), await client.xlen(DEAD)
        finally:
            await client.aclose()

    assert _run(counts()) == (2, 0)
    audit = [json.loads(r.message) for r in caplog.records if r.name == "nexus_events.audit"]
    assert [a["dead_entry"] for a in audit] == [dead_id, other]
    assert audit[0]["action"] == "requeue"
    assert audit[0]["event_id"] == envelope["id"]


def test_emit_wstrzykuje_zdarzenie_w_przedsionku(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    path = tmp_path / "event.json"
    path.write_text(encode_envelope(file_event()).decode(), encoding="utf-8")
    args = ["emit", "--file", str(path), *_connection_args(valkey_instance, "test")]
    assert main(args) == 0
    (line,) = _lines(capsys)

    async def length() -> int:
        client = connect(valkey_instance.settings("test"))
        try:
            return await client.xlen(f"test:{STREAM}")
        finally:
            await client.aclose()

    assert "-" in line["id"]
    assert _run(length()) == 1


def test_emit_jest_zablokowane_na_produkcji(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    path = tmp_path / "event.json"
    path.write_text(encode_envelope(file_event()).decode(), encoding="utf-8")
    assert main(["emit", "--file", str(path), *_connection_args(valkey_instance)]) == 1
    assert "tylko w instancji przedsionków" in capsys.readouterr().err


def test_emit_odrzuca_typ_spoza_rejestru(
    valkey_instance: ValkeyInstance, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    envelope = {**file_event(), "type": "cloud.nic.nie_ma"}
    path = tmp_path / "event.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    assert main(["emit", "--file", str(path), *_connection_args(valkey_instance, "test")]) == 1
    assert "spoza rejestru" in capsys.readouterr().err


def test_acl_wypisuje_wiersze_z_rejestru_typow(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["acl", "--environment", "test"]) == 0
    lines = capsys.readouterr().out.splitlines()
    cloud = next(line for line in lines if line.startswith("user nexus_cloud "))
    assert "(+xadd ~test:nexus:events:cloud)" in cloud


def test_acl_czyta_rejestr_z_pliku(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    from nexus_api_contracts.contracts_data import load_json

    path = tmp_path / "registry.json"
    document = load_json("events/registry.json")
    document["types"] = [t for t in document["types"] if t["owner"] == "cloud"]
    path.write_text(json.dumps(document), encoding="utf-8")
    assert main(["acl", "--registry", str(path), "--environment", "produkcja"]) == 0
    assert "user nexus_cloud " in capsys.readouterr().out


def test_brak_ustawien_polaczenia_daje_blad(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DANACO_NEXUS_2_ENVIRONMENT", raising=False)
    monkeypatch.delenv("DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET", raising=False)
    assert main(["tail", STREAM]) == 1
    assert "--environment" in capsys.readouterr().err


def test_ustawienia_ze_zmiennych_srodowiska_i_pliku_hasla(
    valkey_instance: ValkeyInstance,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    password = tmp_path / "password"
    password.write_text("nieistotne\n", encoding="utf-8")
    monkeypatch.setenv("DANACO_NEXUS_2_ENVIRONMENT", "produkcja")
    monkeypatch.setenv("DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET", valkey_instance.socket)
    assert main(["tail", STREAM]) == 0
    capsys.readouterr()
    args = ["tail", STREAM, "--password-file", str(password), "--user", "nieistnieje"]
    assert main(args) == 1
    assert "nexus-events:" in capsys.readouterr().err

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
