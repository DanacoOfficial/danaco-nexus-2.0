# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_account_lifecycle.py
# Responsibility:   Implements test_bus_account_lifecycle.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import asyncio
import base64
import hashlib
from collections.abc import Mapping

import bus_fixtures
import pytest
import sqlalchemy as sa
from bus_fixtures import ValkeyInstance
from bus_support import publish_to_outbox, session_factory
from event_samples import DELETION_ID, SUBJECT, deletion_event
from nexus_events.account_lifecycle import (
    on_deleted,
    on_export_requested,
    repr_digest,
)
from nexus_events.consumer import Consumer, ConsumerConfig
from nexus_events.envelope import build_event
from nexus_events.relay import OutboxRelay
from nexus_events.tables import account_lifecycle_runs

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster
valkey_instance = bus_fixtures.valkey_instance

GROUP = "cloud.events"
STREAM = "nexus:events:identity"
FAST = ConsumerConfig(claim_min_idle_ms=50, block_ms=200, claim_interval_seconds=0.1)
OTHER_SUBJECT = "11111111-2222-4333-8444-555555555555"
EXPORT_ID = "9b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21"


class FakeReceipts:
    def __init__(self, fail_times: int = 0) -> None:
        self.deletions: list[tuple[str, str, str, str, dict[str, int]]] = []
        self.parts: list[tuple[str, str, bytes, str]] = []
        self.fail_times = fail_times

    async def send_deletion_receipt(
        self, subject: str, component: str, deletion_id: str, result: str, counts: Mapping[str, int]
    ) -> None:
        if self.fail_times:
            self.fail_times -= 1
            raise ConnectionError("tożsamość niedostępna")
        self.deletions.append((subject, component, deletion_id, result, dict(counts)))

    async def send_export_part(
        self, export_id: str, component: str, archive: bytes, digest: str
    ) -> None:
        self.parts.append((export_id, component, archive, digest))


class AccountData:
    """Klasa przechowuje dane konta składnika w bazie: tabelę z wierszami konta i licznik wywołań
    usuwania."""

    def __init__(self, sessions, fail: bool = False) -> None:
        self.sessions, self.calls, self.fail = sessions, 0, fail

    async def prepare(self) -> None:
        async with self.sessions() as session, session.begin():
            await session.execute(sa.text("CREATE TABLE app.files (sub uuid, name text)"))
            await session.execute(
                sa.text("INSERT INTO app.files VALUES (:s, 'a'), (:s, 'b')"), {"s": SUBJECT}
            )

    async def delete(self, session, subject: str) -> dict[str, int]:
        self.calls += 1
        if self.fail:
            raise OSError("magazyn niedostępny")
        result = await session.execute(
            sa.text("DELETE FROM app.files WHERE sub = :s"), {"s": subject}
        )
        return {"files": result.rowcount}

    async def rows(self, subject: str = SUBJECT) -> int:
        async with self.sessions() as session:
            return await session.scalar(
                sa.text("SELECT count(*) FROM app.files WHERE sub = :s"), {"s": subject}
            )


async def _run(database: str, valkey: ValkeyInstance, handler, envelopes) -> Consumer:
    sessions = session_factory(database)
    relay = OutboxRelay(database, valkey.settings())
    await publish_to_outbox(sessions, envelopes)
    await relay.publish_pending()
    await relay.close()
    consumer = Consumer(GROUP, handler, valkey.settings(), session_factory=sessions, config=FAST)
    await consumer.ensure_groups()
    await consumer.read_once()
    return consumer


async def _pending(consumer: Consumer) -> int:
    return (await consumer._valkey.xpending(STREAM, GROUP))["pending"]


async def test_usuniecie_konta_zeruje_dane_i_wysyla_jedno_potwierdzenie(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    data, receipts = AccountData(session_factory(database)), FakeReceipts()
    await data.prepare()
    handler = on_deleted("cloud", data.delete, receipts)
    consumer = await _run(database, valkey_instance, handler, [deletion_event()])
    assert await data.rows() == 0
    assert receipts.deletions == [(SUBJECT, "cloud", DELETION_ID, "deleted", {"files": 2})]
    assert await _pending(consumer) == 0
    async with session_factory(database)() as session:
        status = await session.scalar(sa.select(account_lifecycle_runs.c.status))
    assert status == "receipt_sent"
    await consumer.close()


async def test_ponowna_publikacja_z_tym_samym_deletion_id_powtarza_tylko_potwierdzenie(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    data, receipts = AccountData(session_factory(database)), FakeReceipts()
    await data.prepare()
    handler = on_deleted("cloud", data.delete, receipts)
    consumer = await _run(database, valkey_instance, handler, [deletion_event(), deletion_event()])
    assert data.calls == 1
    assert len(receipts.deletions) == 2
    assert receipts.deletions[0] == receipts.deletions[1]
    await consumer.close()


async def test_konto_nieznane_skladnikowi_dostaje_potwierdzenie_z_zerowymi_licznikami(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    data, receipts = AccountData(session_factory(database)), FakeReceipts()
    await data.prepare()
    handler = on_deleted("cloud", data.delete, receipts)
    event = deletion_event(subject=OTHER_SUBJECT)
    consumer = await _run(database, valkey_instance, handler, [event])
    assert receipts.deletions == [(OTHER_SUBJECT, "cloud", DELETION_ID, "deleted", {"files": 0})]
    assert await data.rows() == 2
    await consumer.close()


async def test_magazyn_niedostepny_nie_daje_potwierdzenia_ani_xack(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    data, receipts = AccountData(session_factory(database), fail=True), FakeReceipts()
    await data.prepare()
    handler = on_deleted("cloud", data.delete, receipts)
    consumer = await _run(database, valkey_instance, handler, [deletion_event()])
    assert receipts.deletions == []
    assert await _pending(consumer) == 1
    assert await data.rows() == 2
    await consumer.close()


async def test_nieudane_potwierdzenie_wraca_i_nie_usuwa_danych_drugi_raz(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    data, receipts = AccountData(session_factory(database)), FakeReceipts(fail_times=1)
    await data.prepare()
    handler = on_deleted("cloud", data.delete, receipts)
    consumer = await _run(database, valkey_instance, handler, [deletion_event()])
    assert await _pending(consumer) == 1
    await asyncio.sleep(0.1)
    await consumer.recover_once()
    assert data.calls == 1
    assert len(receipts.deletions) == 1
    assert await _pending(consumer) == 0
    await consumer.close()


def _export_event(parts: list[str]):
    return build_event(
        "identity.account.export_requested",
        source="nexus-identity/worker",
        subject=SUBJECT,
        data={"export_id": EXPORT_ID, "deadline": "2026-10-06T21:15:04Z", "required_parts": parts},
    )


async def test_eksport_wysyla_czesc_z_naglowkiem_repr_digest(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    receipts = FakeReceipts()

    async def build_part(session, subject: str, export_id: str) -> bytes:
        return f"{subject}:{export_id}".encode()

    handler = on_export_requested("cloud", build_part, receipts)
    consumer = await _run(database, valkey_instance, handler, [_export_event(["mail", "cloud"])])
    archive = f"{SUBJECT}:{EXPORT_ID}".encode()
    digest = f"sha-256=:{base64.b64encode(hashlib.sha256(archive).digest()).decode()}:"
    assert receipts.parts == [(EXPORT_ID, "cloud", archive, digest)]
    assert repr_digest(archive) == digest
    await consumer.close()


async def test_eksport_bez_udzialu_skladnika_nie_buduje_czesci(
    database: str, valkey_instance: ValkeyInstance
) -> None:
    receipts = FakeReceipts()

    async def build_part(session, subject: str, export_id: str) -> bytes:
        raise AssertionError("część nie powinna powstać")

    handler = on_export_requested("cloud", build_part, receipts)
    consumer = await _run(database, valkey_instance, handler, [_export_event(["mail"])])
    assert receipts.parts == []
    assert await _pending(consumer) == 0
    await consumer.close()


@pytest.mark.parametrize("factory", [on_deleted, on_export_requested])
async def test_cykl_zycia_wymaga_transakcji_bazy(factory) -> None:
    async def noop(*_args):
        return {}

    handler = factory("cloud", noop, FakeReceipts())
    with pytest.raises(RuntimeError, match="transakcji"):
        await handler(deletion_event(), None)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
