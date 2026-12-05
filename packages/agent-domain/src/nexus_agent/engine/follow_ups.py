# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/follow_ups.py
# Responsibility:   Implements follow_ups.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wiadomości dopisane w trakcie pracy agenta („dopiski”).

Bez dopisków rozmowa przyjmowałaby jedną wiadomość na zadanie: wszystko, co użytkownik
napisał w czasie pracy agenta, dostawałoby odmowę 409, a jedyną drogą, żeby coś agentowi
powiedzieć, byłoby zatrzymanie całego zadania. Silnik agenta (Claude Code CLI z
``--input-format stream-json``) przyjmuje jednak kolejne wiadomości na wejściu: wplata je
w bieżącą pracę przy najbliższej granicy kroku (zaraz po wyniku narzędzia), a gdy tura już
się skończyła, zaczyna od nich następną — sprawdzone na wersji 2.1.270.

Stan dopisku trzyma ``Message.meta["w_locie"]``:

* ``oczekuje`` — zapisany przez API, proces roboczy jeszcze go nie przekazał,
* ``przekazana`` — wpisany na wejście CLI, czeka na przerwę między krokami,
* ``odebrana`` — CLI wplótł go w pracę (echo z ``--replay-user-messages``).

Dopisek, którego agent nie zdążył odebrać przed końcem zadania (koniec pracy, zatrzymanie,
restart procesu roboczego), przechodzi do nowego zadania tej rozmowy — nie ginie. API i proces
roboczy biorą przy tym blokadę wiersza zadania, więc dopisek zapisany w chwili kończenia pracy
trafia albo do przeniesienia, albo — gdy zadanie jest już zamknięte — do nowego zadania.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_agent.db import Message, Run

ON_THE_FLY = "w_locie"
EXPECTS = "oczekuje"
PASSED = "przekazana"
RECEIVED = "odebrana"
UNRECEIVED = (EXPECTS, PASSED)
#: Stan dopisku tylko rośnie. Zapis „przekazana” i echo „odebrana” biegną w dwóch zadaniach
#: procesu roboczego; gdy CLI odpowie echem szybciej, niż zapisze się „przekazana”, spóźniony
#: zapis cofałby stan, a dopisek odebrany przez agenta przeszedłby do następnego zadania.
ORDER = {EXPECTS: 0, PASSED: 1, RECEIVED: 2}


def state(message: Message) -> str | None:
    """Stan dopisku albo ``None``, gdy to zwykła wiadomość otwierająca zadanie."""
    value = (message.meta or {}).get(ON_THE_FLY)
    return value if isinstance(value, str) else None


def from_state(meta: dict[str, Any] | None, new: str) -> dict[str, Any]:
    """Kopia ``meta`` z nowym stanem (nowy słownik — kolumna JSON widzi zmianę)."""
    return {**(meta or {}), ON_THE_FLY: new}


def forward(current: str | None, new: str) -> bool:
    """Czy zmiana stanu idzie naprzód (``oczekuje`` — ``przekazana`` — ``odebrana``)."""
    return ORDER.get(new, -1) > ORDER.get(current or "", -1)


async def move_unreceived(
    session: AsyncSession, run_id: uuid.UUID, conversation_id: uuid.UUID
) -> uuid.UUID | None:
    """Nieodebrane dopiski zakończonego zadania otwierają nowe zadanie tej rozmowy.

    Wiadomości powstają na nowo, zamiast zmieniać ``run_id`` starych: historia rozmowy
    idzie po identyfikatorach wiadomości, a dopisek sprzed końca zadania ma identyfikator
    mniejszy niż ostatnie odpowiedzi agenta — przepięty rozciąłby turę agenta na dwie.
    Zwraca identyfikator nowego zadania albo ``None``, gdy nie było czego przenosić.
    """
    messages = (
        await session.scalars(
            select(Message)
            .where(Message.run_id == run_id, Message.kind == "user")
            .order_by(Message.id)
        )
    ).all()
    overdue = [message for message in messages if state(message) in UNRECEIVED]
    if not overdue:
        return None
    new = Run(conversation_id=conversation_id)
    session.add(new)
    await session.flush()
    for message in overdue:
        meta = {key: value for key, value in (message.meta or {}).items() if key != ON_THE_FLY}
        meta["dopisek_z"] = str(run_id)
        session.add(
            Message(
                conversation_id=conversation_id,
                run_id=new.id,
                role="user",
                kind="user",
                content=message.content,
                meta=meta,
            )
        )
    await session.execute(
        delete(Message).where(Message.id.in_([message.id for message in overdue]))
    )
    return new.id

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
