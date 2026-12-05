# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/notifications/retention.py
# Responsibility:   Implements retention.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, delete, select, update
from sqlalchemy.ext.asyncio import AsyncConnection

from home_api.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationDevice,
    NotificationEmailQueue,
)

FINISHED_DELIVERY_STATES = ("sent", "failed", "dropped")


@dataclass(frozen=True)
class RetentionPolicy:
    """Stałe określają okresy przechowywania z rozdziału „Model danych” rozwiązania o
    powiadomieniach."""

    read_notification: timedelta = timedelta(days=90)
    unread_notification: timedelta = timedelta(days=180)
    delivery: timedelta = timedelta(days=30)
    disabled_device: timedelta = timedelta(days=30)


@dataclass(frozen=True)
class RetentionResult:
    notifications: int
    deliveries: int
    devices: int
    email_variables: int


def affected_rows(result: object) -> int:
    return cast(CursorResult[Any], result).rowcount


DEFAULT_POLICY = RetentionPolicy()


async def purge_expired(
    connection: AsyncConnection, now: datetime, policy: RetentionPolicy = DEFAULT_POLICY
) -> RetentionResult:
    """Usuwa przeterminowane wiersze schematu notifications w jednej transakcji wywołującego.

    Dostawy i kolejka e-mail znikają razem z powiadomieniem przez klucze obce `ON DELETE CASCADE`.
    """
    notifications = await connection.execute(
        delete(Notification).where(
            (Notification.read_at < now - policy.read_notification)
            | (
                Notification.read_at.is_(None)
                & (Notification.created_at < now - policy.unread_notification)
            )
        )
    )
    deliveries = await connection.execute(
        delete(NotificationDelivery).where(NotificationDelivery.created_at < now - policy.delivery)
    )
    devices = await connection.execute(
        delete(NotificationDevice).where(
            NotificationDevice.disabled_at < now - policy.disabled_device
        )
    )
    email_variables = await connection.execute(
        update(NotificationEmailQueue)
        .where(
            NotificationEmailQueue.delivery_id.in_(
                select(NotificationDelivery.id).where(
                    NotificationDelivery.state.in_(FINISHED_DELIVERY_STATES)
                )
            ),
            NotificationEmailQueue.variables != {},
        )
        .values(variables={})
    )
    return RetentionResult(
        notifications=affected_rows(notifications),
        deliveries=affected_rows(deliveries),
        devices=affected_rows(devices),
        email_variables=affected_rows(email_variables),
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
