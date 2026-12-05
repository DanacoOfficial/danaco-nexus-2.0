# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/notifications/test_retention.py
# Responsibility:   Implements test_retention.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Sprzątanie retencji schematu notifications na PostgreSQL 18."""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from home_api.notifications.retention import (
    RetentionPolicy,
    RetentionResult,
    purge_expired,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from ..db.conftest import Database

NOW = datetime(2026, 10, 6, 12, 0, tzinfo=UTC)
SUB = uuid.UUID("00000000-0000-0000-0000-000000000001")


def days_ago(days: float) -> datetime:
    return NOW - timedelta(days=days)


@pytest.fixture
async def connection(migrated: Database) -> AsyncIterator[AsyncConnection]:
    engine = create_async_engine(migrated.cluster.app_url(migrated.name))
    async with engine.begin() as open_connection:
        yield open_connection
        await open_connection.rollback()
    await engine.dispose()


async def insert_notification(
    connection: AsyncConnection, *, created: datetime, read: datetime | None = None
) -> uuid.UUID:
    identifier = uuid.uuid4()
    await connection.execute(
        text(
            "INSERT INTO notifications.notifications "
            "(id, sub, app, kind, event_id, dedupe_key, title, url, created_at, read_at) "
            "VALUES (:id, :sub, 'mail', 'mail.message', :id, :dedupe, 'Nowa wiadomość', "
            "'/mail', :created, :read)"
        ),
        {"id": identifier, "dedupe": str(identifier), "sub": SUB, "created": created, "read": read},
    )
    return identifier


async def insert_delivery(
    connection: AsyncConnection, notification: uuid.UUID, *, created: datetime, state: str = "sent"
) -> uuid.UUID:
    identifier = uuid.uuid4()
    await connection.execute(
        text(
            "INSERT INTO notifications.notification_deliveries "
            "(id, notification_id, channel, state, created_at) "
            "VALUES (:id, :notification, 'email', :state, :created)"
        ),
        {"id": identifier, "notification": notification, "state": state, "created": created},
    )
    return identifier


async def insert_device(connection: AsyncConnection, *, disabled: datetime | None) -> uuid.UUID:
    identifier = uuid.uuid4()
    await connection.execute(
        text(
            "INSERT INTO notifications.notification_devices "
            "(id, sub, channel, endpoint_hash, endpoint_enc, client_id, disabled_at) "
            "VALUES (:id, :sub, 'webpush', :hash, '\\x00', 'nexus-home-web', :disabled)"
        ),
        {"id": identifier, "sub": SUB, "hash": identifier.hex * 2, "disabled": disabled},
    )
    return identifier


async def existing(connection: AsyncConnection, table: str) -> set[uuid.UUID]:
    column = "delivery_id" if table == "notification_email_queue" else "id"
    rows = await connection.execute(text(f"SELECT {column} FROM notifications.{table}"))
    return {row[0] for row in rows}


async def test_read_notifications_expire_after_ninety_days(connection: AsyncConnection) -> None:
    old = await insert_notification(connection, created=days_ago(100), read=days_ago(91))
    recent = await insert_notification(connection, created=days_ago(100), read=days_ago(89))
    result = await purge_expired(connection, NOW)
    assert await existing(connection, "notifications") == {recent}
    assert result.notifications == 1
    assert old not in await existing(connection, "notifications")


async def test_unread_notifications_expire_after_one_hundred_eighty_days(
    connection: AsyncConnection,
) -> None:
    await insert_notification(connection, created=days_ago(181))
    young = await insert_notification(connection, created=days_ago(179))
    await purge_expired(connection, NOW)
    assert await existing(connection, "notifications") == {young}


async def test_deliveries_expire_after_thirty_days(connection: AsyncConnection) -> None:
    notification = await insert_notification(connection, created=days_ago(1))
    await insert_delivery(connection, notification, created=days_ago(31))
    young = await insert_delivery(connection, notification, created=days_ago(29))
    result = await purge_expired(connection, NOW)
    assert await existing(connection, "notification_deliveries") == {young}
    assert result.deliveries == 1


async def test_deleting_notification_removes_deliveries_and_email_queue(
    connection: AsyncConnection,
) -> None:
    notification = await insert_notification(connection, created=days_ago(200))
    delivery = await insert_delivery(connection, notification, created=days_ago(1))
    await connection.execute(
        text(
            "INSERT INTO notifications.notification_email_queue (delivery_id, to_address, template) "
            "VALUES (:id, 'jan@example.pl', 'new-message')"
        ),
        {"id": delivery},
    )
    await purge_expired(connection, NOW)
    assert await existing(connection, "notification_deliveries") == set()
    assert await existing(connection, "notification_email_queue") == set()


async def test_devices_disabled_over_thirty_days_are_removed(connection: AsyncConnection) -> None:
    await insert_device(connection, disabled=days_ago(31))
    recently_disabled = await insert_device(connection, disabled=days_ago(29))
    active = await insert_device(connection, disabled=None)
    result = await purge_expired(connection, NOW)
    assert await existing(connection, "notification_devices") == {recently_disabled, active}
    assert result.devices == 1


async def test_device_removal_keeps_delivery_history(connection: AsyncConnection) -> None:
    device = await insert_device(connection, disabled=days_ago(31))
    notification = await insert_notification(connection, created=days_ago(1))
    delivery = await insert_delivery(connection, notification, created=days_ago(1))
    await connection.execute(
        text("UPDATE notifications.notification_deliveries SET device_id = :device"),
        {"device": device},
    )
    await purge_expired(connection, NOW)
    remaining = await connection.execute(
        text("SELECT device_id FROM notifications.notification_deliveries WHERE id = :id"),
        {"id": delivery},
    )
    assert remaining.scalar_one() is None


@pytest.mark.parametrize(
    ("state", "cleared"), [("sent", True), ("failed", True), ("queued", False)]
)
async def test_email_variables_are_cleared_once_delivery_is_finished(
    connection: AsyncConnection, state: str, cleared: bool
) -> None:
    notification = await insert_notification(connection, created=days_ago(1))
    delivery = await insert_delivery(connection, notification, created=days_ago(1), state=state)
    await connection.execute(
        text(
            "INSERT INTO notifications.notification_email_queue "
            "(delivery_id, to_address, template, variables) "
            "VALUES (:id, 'jan@example.pl', 'new-message', '{\"sender\": \"Anna\"}')"
        ),
        {"id": delivery},
    )
    result = await purge_expired(connection, NOW)
    variables = await connection.execute(
        text("SELECT variables::text FROM notifications.notification_email_queue")
    )
    assert variables.scalar_one() == ("{}" if cleared else '{"sender": "Anna"}')
    assert result.email_variables == (1 if cleared else 0)


async def test_custom_policy_changes_thresholds(connection: AsyncConnection) -> None:
    await insert_notification(connection, created=days_ago(10), read=days_ago(10))
    result = await purge_expired(
        connection, NOW, RetentionPolicy(read_notification=timedelta(days=5))
    )
    assert result == RetentionResult(notifications=1, deliveries=0, devices=0, email_variables=0)


async def test_empty_schema_is_purged_without_effect(connection: AsyncConnection) -> None:
    result = await purge_expired(connection, NOW)
    assert result == RetentionResult(notifications=0, deliveries=0, devices=0, email_variables=0)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
