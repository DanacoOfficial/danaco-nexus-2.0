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

W_LOCIE = "w_locie"
OCZEKUJE = "oczekuje"
PRZEKAZANA = "przekazana"
ODEBRANA = "odebrana"
NIEODEBRANE = (OCZEKUJE, PRZEKAZANA)
#: Stan dopisku tylko rośnie. Zapis „przekazana” i echo „odebrana” biegną w dwóch zadaniach
#: procesu roboczego; gdy CLI odpowie echem szybciej, niż zapisze się „przekazana”, spóźniony
#: zapis cofałby stan, a dopisek odebrany przez agenta przeszedłby do następnego zadania.
KOLEJNOSC = {OCZEKUJE: 0, PRZEKAZANA: 1, ODEBRANA: 2}


def stan(message: Message) -> str | None:
    """Stan dopisku albo ``None``, gdy to zwykła wiadomość otwierająca zadanie."""
    value = (message.meta or {}).get(W_LOCIE)
    return value if isinstance(value, str) else None


def z_stanem(meta: dict[str, Any] | None, nowy: str) -> dict[str, Any]:
    """Kopia ``meta`` z nowym stanem (nowy słownik — kolumna JSON widzi zmianę)."""
    return {**(meta or {}), W_LOCIE: nowy}


def naprzod(obecny: str | None, nowy: str) -> bool:
    """Czy zmiana stanu idzie naprzód (``oczekuje`` → ``przekazana`` → ``odebrana``)."""
    return KOLEJNOSC.get(nowy, -1) > KOLEJNOSC.get(obecny or "", -1)


async def przenies_nieodebrane(
    session: AsyncSession, run_id: uuid.UUID, conversation_id: uuid.UUID
) -> uuid.UUID | None:
    """Nieodebrane dopiski zakończonego zadania otwierają nowe zadanie tej rozmowy.

    Wiadomości powstają na nowo, zamiast zmieniać ``run_id`` starych: historia rozmowy
    idzie po identyfikatorach wiadomości, a dopisek sprzed końca zadania ma identyfikator
    mniejszy niż ostatnie odpowiedzi agenta — przepięty rozciąłby turę agenta na dwie.
    Zwraca identyfikator nowego zadania albo ``None``, gdy nie było czego przenosić.
    """
    wiadomosci = (
        await session.scalars(
            select(Message).where(Message.run_id == run_id, Message.kind == "user").order_by(Message.id)
        )
    ).all()
    zalegle = [wiadomosc for wiadomosc in wiadomosci if stan(wiadomosc) in NIEODEBRANE]
    if not zalegle:
        return None
    nowe = Run(conversation_id=conversation_id)
    session.add(nowe)
    await session.flush()
    for wiadomosc in zalegle:
        meta = {klucz: wartosc for klucz, wartosc in (wiadomosc.meta or {}).items() if klucz != W_LOCIE}
        meta["dopisek_z"] = str(run_id)
        session.add(
            Message(
                conversation_id=conversation_id,
                run_id=nowe.id,
                role="user",
                kind="user",
                content=wiadomosc.content,
                meta=meta,
            )
        )
    await session.execute(delete(Message).where(Message.id.in_([wiadomosc.id for wiadomosc in zalegle])))
    return nowe.id
