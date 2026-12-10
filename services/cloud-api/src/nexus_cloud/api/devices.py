# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/devices.py
# Responsibility:   Implements the device WebDAV credential routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Poświadczenia WebDAV urządzeń (``/api/cloud/v1/devices/{device_id}/webdav-credentials``).

Urządzenie konta (Nexus One, aplikacja Nextcloud) dostaje osobne hasło aplikacji Nextclouda.
Nowe wydanie dla tego samego urządzenia cofa poprzednie hasło, więc urządzenie ma najwyżej jedno
ważne hasło. Wydanie i cofnięcie zapisują wpis ``audit_log`` w transakcji obejmującej wywołanie
Nextclouda. Sprawdzenie, że urządzenie należy do konta, wymaga listy urządzeń ``nexus-identity``
i nie jest jeszcze wykonywane.
"""

import uuid
from typing import Annotated, Final

from fastapi import APIRouter, Path, Request, Response
from nexus_api_contracts.events import uuid7
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud import audit
from nexus_cloud.api.files import Writer
from nexus_cloud.nextcloud.app_passwords import AppPasswords
from nexus_cloud.runtime import Runtime

router = APIRouter()

DeviceId = Annotated[uuid.UUID, Path()]

_LOCK: Final = text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))")
_ACTIVE: Final = text(
    "SELECT id, app_password_enc FROM app.device_webdav_credentials "
    "WHERE user_id = :sub AND device_id = :device AND revoked_at IS NULL"
)
_REVOKED: Final = text(
    "UPDATE app.device_webdav_credentials "
    "SET revoke_requested_at = coalesce(revoke_requested_at, now()), revoked_at = now() "
    "WHERE id = :id"
)
_INSERT: Final = text(
    "INSERT INTO app.device_webdav_credentials "
    "(id, user_id, device_id, token_name, app_password_enc) "
    "VALUES (:id, :sub, :device, :token_name, :app_password_enc)"
)


class WebdavCredentials(BaseModel):
    """Model opisuje dane logowania WebDAV wydane urządzeniu."""

    webdav_url: str
    login: str
    app_password: str


def _entry(
    caller: TokenClaims, request: Request, action: str, device: uuid.UUID, credential: str
) -> audit.AuditEntry:
    return audit.AuditEntry(
        action=action,
        subject_sub=caller.sub,
        actor_id=caller.sub,
        target_type="device",
        target_id=str(device),
        details={"credential_id": credential},
        auth_context=audit.auth_context_of(caller),
        request_id=audit.request_id_of(request),
    )


async def _revoke_active(
    runtime: Runtime,
    session: AsyncSession,
    passwords: AppPasswords,
    caller: TokenClaims,
    request: Request,
    device: uuid.UUID,
) -> None:
    await session.execute(_LOCK, {"key": f"cloud-device:{caller.sub}:{device}"})
    rows = (await session.execute(_ACTIVE, {"sub": caller.sub, "device": device})).all()
    for row in rows:
        credential = str(row.id)
        await passwords.revoke(runtime.accounts.unseal(credential, row.app_password_enc))
        await session.execute(_REVOKED, {"id": row.id})
        await audit.record(
            session,
            _entry(caller, request, "device.webdav_credentials_revoked", device, credential),
        )


@router.post("/devices/{device_id}/webdav-credentials", status_code=201)
async def issue_credentials(
    request: Request, response: Response, caller: Writer, device_id: DeviceId
) -> WebdavCredentials:
    runtime: Runtime = request.app.state.runtime
    account = await runtime.accounts.credentials(caller.sub)
    passwords = AppPasswords(runtime.http, runtime.settings.nextcloud_url, account.user)
    credential = uuid7()
    token_name = f"Nexus device {device_id} {credential}"
    async with runtime.sessions() as session, session.begin():
        await _revoke_active(runtime, session, passwords, caller, request, device_id)
        app_password = await passwords.issue(account.password, token_name)
        try:
            await session.execute(
                _INSERT,
                {
                    "id": credential,
                    "sub": caller.sub,
                    "device": device_id,
                    "token_name": token_name,
                    "app_password_enc": runtime.accounts.seal(credential, app_password),
                },
            )
            await audit.record(
                session,
                _entry(caller, request, "device.webdav_credentials_issued", device_id, credential),
            )
            await session.flush()
        except Exception:
            # Hasło bez wiersza w bazie nie mogłoby zostać cofnięte, więc znika od razu.
            await passwords.revoke(app_password)
            raise
    response.headers["Cache-Control"] = "no-store"
    return WebdavCredentials(
        webdav_url=f"{runtime.settings.nextcloud_public_url}/remote.php/dav/files/{account.user}/",
        login=account.user,
        app_password=app_password,
    )


@router.delete("/devices/{device_id}/webdav-credentials", status_code=204)
async def revoke_credentials(request: Request, caller: Writer, device_id: DeviceId) -> Response:
    runtime: Runtime = request.app.state.runtime
    account = await runtime.accounts.credentials(caller.sub)
    passwords = AppPasswords(runtime.http, runtime.settings.nextcloud_url, account.user)
    async with runtime.sessions() as session, session.begin():
        await _revoke_active(runtime, session, passwords, caller, request, device_id)
    return Response(status_code=204)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
