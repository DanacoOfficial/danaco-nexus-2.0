# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/routes/internal_reports.py
# Responsibility:   Implements internal_reports.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wewnętrzne kolejki zgłoszeń dla panelu operatora (`/api/chat/v1/internal/reports*`).

Rozstrzygnięcie wymaga nagłówka `X-Nexus-Operator` z identyfikatorem operatora, który trafia
do `chat_reports.resolved_by` i `chat_sanctions.created_by`.
"""

import base64
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Query, Request
from nexus_api_contracts.problems import ProblemError
from nexus_api_contracts.tokens import TokenClaims
from pydantic import BaseModel, Field

from nexus_chat.auth import internal_client
from nexus_chat.broker import fanout
from nexus_chat.runtime import Runtime
from nexus_chat.service import moderation
from nexus_chat.service.moderation import Report

router = APIRouter()

_operator_panel, _OPERATOR_PANEL_EXTRA = internal_client(["nexus-platform-service"])
OperatorPanel = Annotated[TokenClaims, Depends(_operator_panel)]


class ReportItem(BaseModel):
    id: str
    reporter_id: str | None
    reported_user_id: str
    conversation_id: str
    message_ids: list[str]
    reason: str
    comment: str | None
    evidence: list[dict[str, Any]]
    state: str
    created_at: datetime
    resolved_by: str | None
    resolved_at: datetime | None
    resolution: str | None
    resolution_reason: str | None


class ReportPage(BaseModel):
    items: list[ReportItem]
    next_cursor: str | None


class Resolution(BaseModel):
    decision: Literal["dismiss", "remove_content", "mute", "suspend"]
    reason: str = Field(min_length=1, max_length=1000)
    until: datetime | None = None


def _runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def _item(report: Report) -> ReportItem:
    return ReportItem(**report.__dict__)


def _encode_cursor(report: Report) -> str:
    raw = f"{report.created_at.isoformat()}|{report.id}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _decode_cursor(cursor: str | None) -> tuple[datetime, str] | None:
    if cursor is None:
        return None
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        at, report_id = raw.split("|", 1)
        return datetime.fromisoformat(at), report_id
    except ValueError as error:
        raise ProblemError(
            "validation-failed",
            "Kursor jest niepoprawny.",
            errors=[{"pointer": "/cursor", "detail": "niepoprawny kursor"}],
        ) from error


@router.get("/reports", openapi_extra=_OPERATOR_PANEL_EXTRA)
async def list_reports(
    request: Request,
    caller: OperatorPanel,
    state: Literal["open", "actioned", "dismissed"] | None = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ReportPage:
    async with _runtime(request).sessions() as session:
        found = await moderation.list_reports(session, state, _decode_cursor(cursor), limit + 1)
    page = found[:limit]
    next_cursor = _encode_cursor(page[-1]) if len(found) > limit else None
    return ReportPage(items=[_item(report) for report in page], next_cursor=next_cursor)


@router.get("/reports/{report_id}", openapi_extra=_OPERATOR_PANEL_EXTRA)
async def get_report(request: Request, caller: OperatorPanel, report_id: str) -> ReportItem:
    async with _runtime(request).sessions() as session:
        found = await moderation.get_report(session, report_id)
    return _item(found)


@router.post("/reports/{report_id}/resolution", openapi_extra=_OPERATOR_PANEL_EXTRA)
async def resolve_report(
    request: Request,
    caller: OperatorPanel,
    report_id: str,
    body: Resolution,
    operator: Annotated[str, Header(alias="X-Nexus-Operator", min_length=1, max_length=256)],
) -> ReportItem:
    runtime = _runtime(request)
    decision = moderation.Decision(body.decision, body.reason, body.until, operator)
    async with runtime.sessions() as session, session.begin():
        before = await moderation.resolve(session, report_id, decision)
    if body.decision == "remove_content":
        for message_id in before.message_ids:
            await fanout.conversation_event(
                runtime,
                before.conversation_id,
                "message.deleted",
                0,
                {"message_id": message_id, "scope": "all"},
            )
    async with runtime.sessions() as session:
        after = await moderation.get_report(session, report_id)
    return _item(after)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
