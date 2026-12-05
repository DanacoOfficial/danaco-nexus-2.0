# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/db/pending_models.py
# Responsibility:   Implements pending_models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Tabele modułu biuro (Poczta, Kalendarz): działania czekające na zatwierdzenie użytkownika."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from nexus_agent.db import ADMIN_OWNER, Base, JsonType, UtcDateTime, utcnow


class PendingAction(Base):
    """Model opisuje działanie przygotowane przez agenta, wykonywane dopiero po zatwierdzeniu w
    interfejsie.

    Pole ``kind`` przyjmuje ``mail`` (wiadomość do wysłania) albo ``kalendarz_usun`` (usunięcie
    wydarzenia).
    ``status``: ``pending``, ``done``, ``cancelled`` albo ``failed``.
    """

    __tablename__ = "pending_actions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(30), index=True)
    # Konto, które zleciło działanie. Bez tego lista oczekujących maili i usunięć pokazywała
    # propozycje wszystkich kont — z adresatami, tematami i treścią cudzych wiadomości.
    owner_id: Mapped[uuid.UUID] = mapped_column(Uuid, default=lambda: ADMIN_OWNER, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    summary: Mapped[str] = mapped_column(String(300), default="")
    payload: Mapped[dict[str, Any]] = mapped_column(JsonType, default=dict)
    run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime(), default=utcnow)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
