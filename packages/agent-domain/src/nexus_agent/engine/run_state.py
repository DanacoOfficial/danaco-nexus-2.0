# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_state.py
# Responsibility:   Implements run_state.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Stan jednego przebiegu: bufory tekstu, wywołania narzędzi i liczniki."""

from __future__ import annotations

import asyncio
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
    Message,
    Run,
)


@dataclass
class StreamBuffer:
    """Łączy drobne fragmenty tekstu w większe zdarzenia (mniej zapisów w bazie)."""

    kind: str
    parts: list[str] = field(default_factory=list)
    last_flush: float = field(default_factory=time.monotonic)


@dataclass
class ToolCallState:
    """Klasa opisuje trwające wywołanie narzędzia (także podagenta) w przebiegu."""

    call_id: int
    name: str
    started: float
    parent: str | None = None
    mcp: bool = False
    agent: bool = False
    background: bool = False
    files: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class RunState:
    """Stan tłumaczenia strumienia CLI na zdarzenia jednego przebiegu."""

    run_id: uuid.UUID
    conversation_id: uuid.UUID
    owner_id: uuid.UUID = ADMIN_OWNER
    text: StreamBuffer = field(default_factory=lambda: StreamBuffer("text.delta"))
    thinking: StreamBuffer = field(default_factory=lambda: StreamBuffer("thinking.delta"))
    calls: dict[str, ToolCallState] = field(default_factory=dict)
    session_id: str = ""
    result: dict[str, Any] | None = None
    results: list[dict[str, Any]] = field(default_factory=list)
    model: str = ""
    voice: bool = False
    init_seen: bool = False
    limit_warned: bool = False
    # Wejście CLI w trybie stream-json (dopiski z czasu pracy, ``nexus.dopiski``).
    input_: asyncio.StreamWriter | None = None
    closed_input: bool = False
    input_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    confirmed_prompt: bool = False
    #: Dopiski wpisane na wejście, na których echo jeszcze czekamy: (id wiadomości, treść).
    in_route: deque[tuple[int, str]] = field(default_factory=deque)
    #: Czy w tle trwają zadania CLI (podagenci, polecenia w tle) — po nich przyjdzie nowa tura.
    background: bool = False
    #: Ostatnia tura skończyła się wynikiem, a nowa jeszcze nie ruszyła.
    after_result: bool = False
    last_event: float = field(default_factory=time.monotonic)
    #: Zużycie wywołań modelu w trwającej turze (id odpowiedzi — usage); wynik tury je zastępuje.
    turn_usage: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Konto, z którego schodzą kredyty (w grupie — założyciela); ustala je strażnik.
    account: uuid.UUID | None = None
    #: Pole zawiera powód zatrzymania przez strażnika („kredyty”, „pulap”, „bezczynnosc”).
    end_reason: str = ""
    #: Ile kredytów może zużyć ten przebieg (``CreditAccounting.run_cap``; 0 = bez pułapu).
    cap: int = 0
    #: Pole zawiera konto Claude bieżącej próby (``nexus.agent.konta``) i konta wypróbowane w
    #: przebiegu.
    claude_account: str = ""
    tried_account: set[str] = field(default_factory=set)
    #: Tryb rozmowy (lista poleceń „/” zależy od trybu).
    mode: str = "chat"
    #: Wysłano żądanie przerwania tury (anulowanie, zatrzymanie, restart, limit czasu).
    interruption: bool = False
    #: Polski komunikat zamiast odpowiedzi lokalnego polecenia CLI (na przykład po /compact).
    confirmation: str = ""
    #: Pole zawiera kontekst głównego agenta po ostatnim wywołaniu modelu (wejście z cache) — dla
    #: /context.
    context: int = 0


@dataclass
class RunJob:
    """Klasa przechowuje dane zadania wczytane przed startem przebiegu."""

    run: Run
    conversation: Conversation | None
    messages: list[Message]
    meta: dict[str, Any]
    mode: str
    guest: bool
    timeout_minutes: int
    remaining_s: float

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
