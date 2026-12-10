# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/identity_events.py
# Responsibility:   Handles identity events of the cloud.events consumer group.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Obsługa zdarzeń ``identity.*`` w grupie ``cloud.events`` procesu roboczego.

- ``identity.account.created`` zakłada konto Nextcloud użytkownika (idempotentnie).
- ``identity.device.revoked`` cofa hasła aplikacji WebDAV urządzenia ``data.device_id``.
- ``identity.credentials.changed`` cofa hasła aplikacji wszystkich urządzeń konta.

Cofnięcie zapisuje wpis ``audit_log`` z wykonawcą systemowym w transakcji konsumenta, a hasło
w Nextcloudzie znika przed zatwierdzeniem transakcji. Usunięcie konta i eksport danych wymagają
potwierdzeń w ``nexus-identity`` i są obsługiwane razem z konfiguracją tożsamości. Pozostałe typy
grupy są pomijane.
"""

import logging
from typing import Any, Final

from nexus_events.consumer import Handler
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud import audit
from nexus_cloud.nextcloud.app_passwords import AppPasswords
from nexus_cloud.runtime import Runtime

LOGGER = logging.getLogger("nexus_cloud.identity_events")

ACTOR: Final = "nexus-cloud/worker"

_ACTIVE: Final = text(
    "SELECT id, device_id, app_password_enc FROM app.device_webdav_credentials "
    "WHERE user_id = :sub AND revoked_at IS NULL "
    "AND (CAST(:device AS text) IS NULL OR device_id::text = :device) FOR UPDATE"
)
_REVOKED: Final = text(
    "UPDATE app.device_webdav_credentials "
    "SET revoke_requested_at = coalesce(revoke_requested_at, now()), revoked_at = now() "
    "WHERE id = :id"
)


async def revoke_credentials(
    runtime: Runtime, session: AsyncSession, sub: str, device: str | None, envelope_id: str
) -> int:
    """Funkcja cofa ważne hasła aplikacji konta ``sub`` (jednego urządzenia albo wszystkich) i
    zwraca ich liczbę."""
    rows = (await session.execute(_ACTIVE, {"sub": sub, "device": device})).all()
    if not rows:
        return 0
    account = await runtime.accounts.credentials(sub)
    passwords = AppPasswords(runtime.http, runtime.settings.nextcloud_url, account.user)
    for row in rows:
        credential = str(row.id)
        await passwords.revoke(runtime.accounts.unseal(credential, row.app_password_enc))
        await session.execute(_REVOKED, {"id": row.id})
        await audit.record(
            session,
            audit.AuditEntry(
                action="device.webdav_credentials_revoked",
                subject_sub=sub,
                actor_id=ACTOR,
                actor_type="system",
                target_type="device",
                target_id=str(row.device_id),
                details={"credential_id": credential, "event_id": envelope_id},
            ),
        )
    return len(rows)


def handler(runtime: Runtime) -> Handler:
    """Funkcja zwraca handler konsumenta grupy ``cloud.events``."""

    async def handle(envelope: dict[str, Any], session: AsyncSession | None) -> None:
        if session is None:
            raise RuntimeError("grupa cloud.events wymaga transakcji bazy")
        kind, sub, data = envelope["type"], envelope["subject"], envelope.get("data") or {}
        if kind == "identity.account.created":
            await runtime.accounts.credentials(sub)
        elif kind == "identity.device.revoked":
            await revoke_credentials(runtime, session, sub, str(data["device_id"]), envelope["id"])
        elif kind == "identity.credentials.changed":
            await revoke_credentials(runtime, session, sub, None, envelope["id"])
        else:
            LOGGER.debug("zdarzenie %s pominięte w grupie cloud.events", kind)

    return handle


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
