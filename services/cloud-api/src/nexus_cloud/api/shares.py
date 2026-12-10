# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/api/shares.py
# Responsibility:   Implements the public link share routes of the account drive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Trasy udostępniania linkiem publicznym (``/api/cloud/v1/shares``).

Link publiczny powstaje w Nextcloudzie (API OCS ``files_sharing``) danymi konta, które udostępnia.
Utworzenie i odwołanie linku zapisują wpis ``audit_log`` (``share.public_created``,
``share.revoked``) i zdarzenie ``cloud.share.created`` albo ``cloud.share.deleted`` w transakcji
obejmującej wywołanie Nextclouda. Udostępnienie innemu kontu Nexus (``type = user``) wymaga
rozpoznania odbiorcy przez ``nexus-identity`` i nie jest jeszcze dostępne. Uprawnienie planu
``cloud.share_links`` zależy od trasy uprawnień ``nexus-billing`` i nie jest jeszcze sprawdzane.
"""

from datetime import UTC, date, datetime
from typing import Annotated, Any, Final, Literal

from fastapi import APIRouter, Path, Request, Response
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from nexus_events.envelope import build_event
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud import audit
from nexus_cloud.api.files import Reader, Writer, client_for
from nexus_cloud.files import paths
from nexus_cloud.nextcloud.shares import LinkShare, ShareClient, permissions_for
from nexus_cloud.runtime import Runtime

router = APIRouter()

SOURCE: Final = "nexus-cloud/api"

ShareId = Annotated[str, Path(pattern=r"^[0-9]{1,20}$")]


class ShareItem(BaseModel):
    """Model opisuje link publiczny."""

    share_id: str
    type: Literal["link"] = "link"
    path: str
    file_id: int
    permission: Literal["read", "edit"]
    url: str
    expires_on: date | None
    has_password: bool
    label: str


class CreateShareRequest(BaseModel):
    type: Literal["link"]
    path: str = Field(min_length=1)
    permission: Literal["read", "edit"] = "read"
    password: str | None = Field(default=None, min_length=8, max_length=200)
    expires_on: date | None = None
    label: str | None = Field(default=None, max_length=255)


class UpdateShareRequest(BaseModel):
    permission: Literal["read", "edit"] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=200)
    expires_on: date | None = None
    label: str | None = Field(default=None, max_length=255)


def _item(share: LinkShare) -> ShareItem:
    return ShareItem(
        share_id=share.share_id,
        path=share.path,
        file_id=share.file_id,
        permission="edit" if share.permission == "edit" else "read",
        url=share.url,
        expires_on=share.expires_on,
        has_password=share.has_password,
        label=share.label,
    )


def _future(expires_on: date | None) -> None:
    if expires_on is not None and expires_on <= datetime.now(UTC).date():
        raise ProblemError(
            "validation-failed",
            "Data wygaśnięcia linku musi być późniejsza niż dzisiaj.",
            errors=[{"pointer": "/expires_on", "detail": "data w przeszłości albo dzisiejsza"}],
        )


async def _shares(request: Request, caller: TokenClaims) -> ShareClient:
    runtime: Runtime = request.app.state.runtime
    return await runtime.shares(caller.sub)


@router.get("/shares")
async def list_shares(request: Request, caller: Reader, path: str) -> list[ShareItem]:
    shares = await _shares(request, caller)
    return [_item(share) for share in await shares.for_path(paths.normalize(path))]


@router.post("/shares", status_code=201)
async def create_share(request: Request, caller: Writer, body: CreateShareRequest) -> ShareItem:
    _future(body.expires_on)
    target = paths.item(body.path)
    entry = await (await client_for(request, caller)).info(target)
    shares = await _shares(request, caller)
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session, session.begin():
        created = await shares.create(
            target,
            permissions_for(body.permission, entry.is_folder),
            password=body.password,
            expires_on=body.expires_on,
            label=body.label,
        )
        try:
            await _record(request, caller, session, created, "share.public_created")
        except Exception:
            # Link bez wpisu audytu i zdarzenia nie może zostać w Nextcloudzie.
            await shares.delete(created.share_id)
            raise
    return _item(created)


@router.patch("/shares/{share_id}")
async def update_share(
    request: Request, caller: Writer, share_id: ShareId, body: UpdateShareRequest
) -> ShareItem:
    _future(body.expires_on)
    shares = await _shares(request, caller)
    current = await shares.get(share_id)
    changes: dict[str, str] = {}
    if body.permission is not None:
        is_folder = (await (await client_for(request, caller)).info(current.path)).is_folder
        changes["permissions"] = str(permissions_for(body.permission, is_folder))
    if body.password is not None:
        changes["password"] = body.password
    if body.expires_on is not None:
        changes["expireDate"] = body.expires_on.isoformat()
    if body.label is not None:
        changes["label"] = body.label
    return _item(await shares.update(share_id, changes) if changes else current)


@router.delete("/shares/{share_id}", status_code=204)
async def delete_share(request: Request, caller: Writer, share_id: ShareId) -> Response:
    shares = await _shares(request, caller)
    current = await shares.get(share_id)
    runtime: Runtime = request.app.state.runtime
    async with runtime.sessions() as session, session.begin():
        await _record(request, caller, session, current, "share.revoked")
        await shares.delete(share_id)
    return Response(status_code=204)


async def _record(
    request: Request, caller: TokenClaims, session: AsyncSession, share: LinkShare, action: str
) -> None:
    runtime: Runtime = request.app.state.runtime
    request_id = audit.request_id_of(request)
    await audit.record(
        session,
        audit.AuditEntry(
            action=action,
            subject_sub=caller.sub,
            actor_id=caller.sub,
            target_type="share",
            target_id=share.share_id,
            details={"file_id": share.file_id, "share_type": "link"},
            auth_context=audit.auth_context_of(caller),
            request_id=request_id,
        ),
    )
    if action == "share.public_created":
        data: dict[str, Any] = {
            "object_id": share.share_id,
            "permission": share.permission,
            "expires_on": share.expires_on.isoformat() if share.expires_on else None,
            "has_password": share.has_password,
            "file_id": str(share.file_id),
            "share_type": "link",
            "recipient_user_id": None,
        }
        event_type = "cloud.share.created"
    else:
        data = {
            "object_id": share.share_id,
            "file_id": str(share.file_id),
            "share_type": "link",
            "recipient_user_id": None,
            "reason": "revoked",
        }
        event_type = "cloud.share.deleted"
    envelope = build_event(
        event_type, source=SOURCE, subject=caller.sub, data=data, request_id=request_id
    )
    await runtime.outbox.add(session, envelope)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
