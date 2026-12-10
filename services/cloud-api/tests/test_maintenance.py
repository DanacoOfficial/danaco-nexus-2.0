# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_maintenance.py
# Responsibility:   Tests the periodic clean-up of the cloud service database.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Okresowe sprzątanie bazy na prawdziwym PostgreSQL."""

import asyncio
from datetime import UTC, datetime, timedelta

import sqlalchemy

from nexus_cloud import database, maintenance
from support.postgres import PostgresCluster


def test_prune_removes_only_expired_rows(
    postgres_cluster: PostgresCluster, database_name: str
) -> None:
    url = postgres_cluster.url(database_name)
    now = datetime.now(UTC)
    sync = sqlalchemy.create_engine(url)
    try:
        with sync.begin() as connection:
            connection.execute(
                sqlalchemy.text(
                    "INSERT INTO app.nextcloud_webhook_receipts (nextcloud_event_key, received_at) "
                    "VALUES ('stary', :old), ('nowy', :new)"
                ),
                {"old": now - timedelta(days=9), "new": now - timedelta(days=1)},
            )
            connection.execute(
                sqlalchemy.text(
                    "INSERT INTO app.nextcloud_file_state (file_id, user_id, etag, updated_at) "
                    "VALUES (1, 'a', 'e1', :old), (2, 'a', 'e2', :new)"
                ),
                {"old": now - timedelta(days=500), "new": now},
            )

        async def prune() -> int:
            engine = database.create_engine(url)
            try:
                return await maintenance.prune(database.create_sessions(engine), now)
            finally:
                await engine.dispose()

        assert asyncio.run(prune()) == 2
        with sync.connect() as connection:
            keys = connection.execute(
                sqlalchemy.text("SELECT nextcloud_event_key FROM app.nextcloud_webhook_receipts")
            ).scalars()
            assert list(keys) == ["nowy"]
            files = connection.execute(
                sqlalchemy.text("SELECT file_id FROM app.nextcloud_file_state")
            ).scalars()
            assert list(files) == [2]
    finally:
        sync.dispose()


def test_run_forever_stops_on_event(postgres_cluster: PostgresCluster, database_name: str) -> None:
    url = postgres_cluster.url(database_name)

    async def scenario() -> None:
        engine = database.create_engine(url)
        stop = asyncio.Event()
        task = asyncio.create_task(maintenance.run_forever(database.create_sessions(engine), stop))
        await asyncio.sleep(0.2)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        await engine.dispose()

    asyncio.run(scenario())


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
