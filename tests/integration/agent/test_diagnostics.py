"""Diagnostyka środowiska agenta: kolejka zadań i odporność na błąd pojedynczej kontroli."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run, utcnow
from nexus_agent.diagnostics import programs, run_checks
from nexus_agent.diagnostics.check import Check
from nexus_agent.diagnostics.services import QUEUE_ALARM_MIN, check_queue


def test_diagnostyka_widzi_zadania_stojace_w_kolejce(tmp_path: Path) -> None:
    """Instalacja bez procesu roboczego przyjmuje zadania i nigdy ich nie wykonuje.

    Jedynym śladem jest zaległość w kolejce — dlatego diagnostyka pyta o nią wprost.
    """

    ustawienia = Settings(
        data_dir=tmp_path / "dane",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'kolejka.db').as_posix()}",
    )

    async def przygotuj(wiek_minut: int) -> None:
        baza = Database(ustawienia.database_url)
        await baza.create_schema()
        async with baza.session() as sesja:
            rozmowa = Conversation(title="Próba")
            sesja.add(rozmowa)
            await sesja.flush()
            sesja.add(
                Run(
                    conversation_id=rozmowa.id,
                    status="queued",
                    created_at=utcnow() - timedelta(minutes=wiek_minut),
                )
            )
        await baza.close()

    async def sprawdz() -> tuple[bool, str]:
        wynik = await check_queue(ustawienia)
        return wynik.ok, wynik.detail

    # Zadanie świeżo w kolejce to normalna praca, nie usterka.
    asyncio.run(przygotuj(0))
    assert asyncio.run(sprawdz())[0] is True

    asyncio.run(przygotuj(QUEUE_ALARM_MIN + 10))
    ok, szczegoly = asyncio.run(sprawdz())
    assert ok is False
    assert "proces roboczy" in szczegoly


def test_diagnostyka_kolejki_przy_dlugich_pracach(tmp_path: Path) -> None:
    """Wznowiony przebieg i komplet zajętych miejsc to zwykła praca, nie martwy proces roboczy."""

    ustawienia = Settings(
        data_dir=tmp_path / "dane",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'kolejka.db').as_posix()}",
        worker_concurrency=1,
    )

    async def dodaj(**pola: Any) -> None:
        baza = Database(ustawienia.database_url)
        await baza.create_schema()
        async with baza.session() as sesja:
            rozmowa = Conversation(title="Próba")
            sesja.add(rozmowa)
            await sesja.flush()
            sesja.add(Run(conversation_id=rozmowa.id, **pola))
        await baza.close()

    async def sprawdz() -> tuple[bool, str]:
        wynik = await check_queue(ustawienia)
        return wynik.ok, wynik.detail

    # Wznowiony po wydaniu: założony godziny temu, ale w kolejce dopiero od chwili.
    dawno = utcnow() - timedelta(hours=5)
    asyncio.run(dodaj(status="queued", created_at=dawno, heartbeat_at=utcnow(), wznowienia=1))
    assert asyncio.run(sprawdz())[0] is True

    # Zaległość przy komplecie zajętych miejsc: zadanie czeka na miejsce, nie na proces.
    asyncio.run(dodaj(status="running", heartbeat_at=utcnow()))
    asyncio.run(dodaj(status="queued", created_at=utcnow() - timedelta(minutes=QUEUE_ALARM_MIN + 10)))
    ok, szczegoly = asyncio.run(sprawdz())
    assert ok is True and "wolne miejsce" in szczegoly


def test_diagnostyka_nie_przewraca_sie_na_jednej_kontroli(monkeypatch: pytest.MonkeyPatch) -> None:
    """Po to uruchamia się diagnostykę, żeby zobaczyć wszystko, co nie działa.

    Kontrola mowy wywoływała `ffmpeg`; brak programu wychodził jako `FileNotFoundError`
    i przerywał diagnostyka w połowie — reszty kontroli nikt już nie zobaczył.
    """
    def wybuch() -> Check:
        raise FileNotFoundError(2, "No such file or directory", "ffmpeg")

    monkeypatch.setattr(programs, "check_font", wybuch)

    wyniki = run_checks(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    przerwane = [wynik for wynik in wyniki if wynik.name == "kontrola przerwana"]
    assert len(przerwane) == 1
    assert "ffmpeg" in przerwane[0].detail
    # Pozostałe kontrole i tak się wykonały.
    assert len(wyniki) > 5
