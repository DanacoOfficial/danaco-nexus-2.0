# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/audit.py
# Responsibility:   Records irreversible actions in the chained audit log.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Dziennik audytu działań nieodwracalnych (``app.audit_log``, ADR 0013 rozdział 8).

Każdy wpis wiąże się z poprzednim: ``entry_hash`` = SHA-256(``prev_hash`` || kanoniczny JSON
wpisu). Kanoniczny JSON ma klucze w porządku leksykograficznym, separatory bez spacji i znaki
spoza ASCII bez ucieczek; wpisy zawierają wyłącznie napisy, liczby całkowite, wartości logiczne
i ``null``, dla których taki zapis jest zgodny z RFC 8785. Kolejność wpisów wyznacza blokada
doradcza składnika trwająca do końca transakcji zapisu.
"""

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from fastapi import Request
from nexus_api_contracts.events import uuid7
from nexus_api_contracts.tokens import TokenClaims
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

COMPONENT: Final = "cloud"

#: Pierwszy wpis łańcucha ma taki skrót poprzednika.
GENESIS: Final = bytes(32)

_LOCK: Final = text("SELECT pg_advisory_xact_lock(hashtextextended('cloud-audit-log', 0))")
_LAST: Final = text("SELECT entry_hash FROM app.audit_log ORDER BY time DESC, id DESC LIMIT 1")
_INSERT: Final = text(
    "INSERT INTO app.audit_log (id, time, component, action, outcome, actor_type, actor_id, "
    "subject_sub, request_id, target_type, target_id, details, auth_context, prev_hash, "
    "entry_hash) VALUES (:id, :time, :component, :action, :outcome, :actor_type, :actor_id, "
    ":subject_sub, :request_id, :target_type, :target_id, CAST(:details AS jsonb), "
    "CAST(:auth_context AS jsonb), :prev_hash, :entry_hash)"
)


@dataclass(frozen=True)
class AuditEntry:
    """Klasa opisuje działanie zapisywane w dzienniku audytu."""

    action: str
    subject_sub: str
    actor_id: str | None
    target_type: str | None = None
    target_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    auth_context: dict[str, Any] | None = None
    request_id: str | None = None
    outcome: str = "success"
    actor_type: str = "user"


def request_id_of(request: Request) -> str | None:
    """Funkcja zwraca identyfikator żądania z ``X-Request-Id``, gdy jest poprawnym UUID."""
    raw = request.headers.get("x-request-id")
    try:
        return str(uuid.UUID(raw)) if raw else None
    except ValueError:
        return None


def auth_context_of(caller: TokenClaims) -> dict[str, Any]:
    """Funkcja zwraca kontekst uwierzytelnienia wpisu: ``auth_time``, ``amr`` i klienta."""
    context = {key: caller.raw[key] for key in ("auth_time", "amr") if key in caller.raw}
    return {**context, "client_id": caller.client_id}


def canonical(document: dict[str, Any]) -> bytes:
    """Funkcja zwraca kanoniczny zapis JSON wpisu."""
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def entry_hash(previous: bytes, document: dict[str, Any]) -> bytes:
    """Funkcja zwraca skrót wpisu powiązany ze skrótem poprzednika."""
    return hashlib.sha256(previous + canonical(document)).digest()


async def record(session: AsyncSession, entry: AuditEntry, now: datetime | None = None) -> str:
    """Funkcja dopisuje wpis w bieżącej transakcji i zwraca jego identyfikator."""
    moment = (now or datetime.now(UTC)).astimezone(UTC)
    identifier = uuid7()
    document: dict[str, Any] = {
        "id": identifier,
        "time": moment.isoformat(),
        "component": COMPONENT,
        "action": entry.action,
        "outcome": entry.outcome,
        "actor_type": entry.actor_type,
        "actor_id": entry.actor_id,
        "subject_sub": entry.subject_sub,
        "request_id": entry.request_id,
        "target_type": entry.target_type,
        "target_id": entry.target_id,
        "details": entry.details,
        "auth_context": entry.auth_context,
    }
    await session.execute(_LOCK)
    previous = (await session.execute(_LAST)).scalar_one_or_none() or GENESIS
    await session.execute(
        _INSERT,
        {
            **document,
            "id": uuid.UUID(identifier),
            "time": moment,
            "request_id": uuid.UUID(entry.request_id) if entry.request_id else None,
            "details": json.dumps(entry.details, ensure_ascii=False),
            "auth_context": None
            if entry.auth_context is None
            else json.dumps(entry.auth_context, ensure_ascii=False),
            "prev_hash": bytes(previous),
            "entry_hash": entry_hash(bytes(previous), document),
        },
    )
    return identifier


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
