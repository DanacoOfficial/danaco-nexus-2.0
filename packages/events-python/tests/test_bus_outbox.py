# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_outbox.py
# Responsibility:   Implements test_bus_outbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import bus_fixtures
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from bus_fixtures import sync_url
from bus_support import publish_to_outbox, session_factory
from event_samples import file_event
from nexus_events import migrations
from nexus_events.outbox import Outbox
from nexus_events.tables import event_outbox
from sqlalchemy import create_engine, inspect

database = bus_fixtures.database
postgres_cluster = bus_fixtures.postgres_cluster


async def _rows(database: str) -> list[sa.Row]:
    async with session_factory(database)() as session:
        return list((await session.execute(sa.select(event_outbox))).all())


async def test_wiersz_trafia_do_outboksu_ze_strumieniem_srodowiska(database: str) -> None:
    envelope = file_event()
    await publish_to_outbox(session_factory(database), [envelope], environment="przedsionek")
    (row,) = await _rows(database)
    assert row.id == envelope["id"]
    assert row.stream == "staging:nexus:events:cloud"
    assert row.envelope == envelope
    assert (row.attempts, row.published_at) == (0, None)


async def test_rollback_nie_zostawia_wiersza(database: str) -> None:
    async with session_factory(database)() as session:
        transaction = await session.begin()
        await Outbox("produkcja").add(session, file_event())
        await transaction.rollback()
    assert await _rows(database) == []


async def test_powtorne_dodanie_tej_samej_koperty_nie_dubluje_wiersza(database: str) -> None:
    envelope = file_event()
    await publish_to_outbox(session_factory(database), [envelope, envelope])
    assert len(await _rows(database)) == 1


async def test_migracja_cyklu_zycia_konta_ma_odwrotnosc(postgres_cluster) -> None:

    name = "migration_downgrade"
    postgres_cluster.create_database(name)
    engine = create_engine(sync_url(postgres_cluster.url(name, "psycopg")))
    with engine.begin() as connection:
        migrations.downgrade(Operations(MigrationContext.configure(connection)))
    assert "account_lifecycle_runs" not in inspect(engine).get_table_names(schema="app")
    engine.dispose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
