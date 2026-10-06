"""Wiadomości dopisane w trakcie pracy agenta (``nexus.dopiski``).

Do 27 września 2026 każda wiadomość do rozmowy z trwającym zadaniem dostawała 409, a jedyną
drogą, żeby coś agentowi powiedzieć, było zatrzymanie pracy. Teraz wiadomość idzie na wejście
CLI i agent dostaje ją po bieżącym kroku; nieodebrana przechodzi do następnego zadania.
Atrapa CLI (``tests/fake_claude.py``, scenariusz ``dopisek``) czeka w połowie tury na dopisek
i wplata go w pracę tak jak prawdziwe CLI 2.1.270.
"""

from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select, update
from support.run_setup import add_run, events, prepare

from nexus_agent.engine import follow_ups
from nexus_agent.engine.runner import AgentRunner
from nexus_agent_api.conversations import _dolacz_do_trwajacego, build_turns
from nexus_agent.db import Database, Message, Run

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX")


def tresc(tekst: str) -> tuple[list[dict], dict]:
    return [{"type": "text", "text": tekst}], {"text": tekst, "file_ids": [], "voice": False}


async def wiadomosci(database: Database, conversation_id: uuid.UUID) -> list[Message]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
                )
            ).all()
        )


async def przebiegi(database: Database, conversation_id: uuid.UUID) -> dict[uuid.UUID, Run]:
    async with database.session() as session:
        wszystkie = (await session.scalars(select(Run).where(Run.conversation_id == conversation_id))).all()
    return {run.id: run for run in wszystkie}


async def ustaw_status(database: Database, run_id: uuid.UUID, status: str) -> None:
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(status=status))


async def test_dopisek_trafia_do_trwajacej_pracy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_CLAUDE_SLEEP", "20")
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "dopisek"
    )
    await ustaw_status(database, run_id, "running")
    zadanie = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(200):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.05)

    content, meta = tresc("Zrób to na niebiesko")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz is not None and odpowiedz["run_id"] == str(run_id)
    dopisek_id = odpowiedz["dopisek"]

    # Atrapa czeka na dopisek do 20 s; odebrany kończy turę po sekundzie, dwóch.
    await asyncio.wait_for(zadanie, 15)
    runs = await przebiegi(database, conversation_id)
    assert runs[run_id].status == "done"
    assert len(runs) == 1, "odebrany dopisek nie może otwierać nowego zadania"

    zapisane = {wiadomosc.id: wiadomosc for wiadomosc in await wiadomosci(database, conversation_id)}
    assert follow_ups.stan(zapisane[dopisek_id]) == follow_ups.ODEBRANA
    typy = [event.type for event in await events(database, run_id)]
    assert "dopisek" in typy and "dopisek.odebrany" in typy
    assert typy.index("dopisek") < typy.index("dopisek.odebrany") < typy.index("run.completed")
    tekst = "".join(
        str(event.data.get("text", ""))
        for event in await events(database, run_id)
        if event.type == "text.delta"
    )
    assert "Uwzględniam: Zrób to na niebiesko" in tekst

    # Historia: jedna tura agenta z dopiskiem w środku, nie rozcięta na dwie.
    tury = build_turns(list(zapisane.values()), {}, {}, runs)
    tury_agenta = [tura for tura in tury if tura["type"] == "assistant"]
    assert len(tury_agenta) == 1
    elementy = tury_agenta[0]["items"]
    dopisek = next(element for element in elementy if element["kind"] == "dopisek")
    assert dopisek == {
        "kind": "dopisek",
        "id": dopisek_id,
        "text": "Zrób to na niebiesko",
        "files": [],
        "stan": follow_ups.ODEBRANA,
    }
    assert [tura["type"] for tura in tury] == ["user", "assistant"]


async def test_dopisek_po_wyniku_otwiera_kolejna_ture_tego_samego_zadania(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(tmp_path, monkeypatch, "text")
    await ustaw_status(database, run_id, "running")
    # Dopisek czeka w bazie, zanim CLI skończy pierwszą turę: przy wyniku idzie na wejście
    # i atrapa (jak prawdziwe CLI) zaczyna od niego kolejną turę, zamiast zakończyć pracę.
    content, meta = tresc("A jeszcze jedno")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz is not None
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)

    runs = await przebiegi(database, conversation_id)
    assert runs[run_id].status == "done" and len(runs) == 1
    tekst = "".join(
        str(event.data.get("text", ""))
        for event in await events(database, run_id)
        if event.type == "text.delta"
    )
    assert "Po wyniku: A jeszcze jedno" in tekst
    zapisane = {wiadomosc.id: wiadomosc for wiadomosc in await wiadomosci(database, conversation_id)}
    assert follow_ups.stan(zapisane[odpowiedz["dopisek"]]) == follow_ups.ODEBRANA


async def test_nieodebrany_dopisek_przechodzi_do_nowego_zadania(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "crash"
    )
    await ustaw_status(database, run_id, "running")
    content, meta = tresc("Nie zgub tego")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz is not None
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)

    runs = await przebiegi(database, conversation_id)
    assert runs[run_id].status == "failed"
    nowe = [run for run in runs.values() if run.id != run_id]
    assert len(nowe) == 1 and nowe[0].status == "queued"
    zapisane = await wiadomosci(database, conversation_id)
    assert all(wiadomosc.id != odpowiedz["dopisek"] for wiadomosc in zapisane)
    przeniesiona = [wiadomosc for wiadomosc in zapisane if wiadomosc.run_id == nowe[0].id]
    assert len(przeniesiona) == 1
    assert przeniesiona[0].content == content
    assert follow_ups.stan(przeniesiona[0]) is None
    assert przeniesiona[0].meta["dopisek_z"] == str(run_id)
    # Przeniesiona wiadomość jest zwykłą wiadomością nowego zadania, za turą poprzedniego.
    tury = build_turns(zapisane, {}, {}, runs)
    assert [(tura["type"], tura["run_id"]) for tura in tury][-2:] == [
        ("user", str(nowe[0].id)),
        ("assistant", str(nowe[0].id)),
    ]


async def test_zatrzymanie_nie_gubi_dopisku(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(tmp_path, monkeypatch, "hang")
    await ustaw_status(database, run_id, "running")
    zadanie = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(200):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.05)
    content, meta = tresc("Po zatrzymaniu też odpowiedz")
    assert await _dolacz_do_trwajacego(database, conversation_id, content, meta, []) is not None
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
    await asyncio.wait_for(zadanie, 30)

    runs = await przebiegi(database, conversation_id)
    assert runs[run_id].status == "cancelled"
    nowe = [run for run in runs.values() if run.id != run_id]
    assert len(nowe) == 1 and nowe[0].status == "queued"


async def test_wiadomosc_do_zatrzymywanego_zadania_otwiera_nastepne(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    async with database.session() as session:
        await session.execute(
            update(Run).where(Run.id == run_id).values(status="running", cancel_requested=True)
        )
    content, meta = tresc("Zacznij od nowa")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz is not None and odpowiedz["dolaczona"] is True
    assert odpowiedz["run_id"] != str(run_id)
    runs = await przebiegi(database, conversation_id)
    assert runs[uuid.UUID(odpowiedz["run_id"])].status == "queued"


async def test_wolna_rozmowa_nie_jest_dopiskiem(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await ustaw_status(database, run_id, "done")
    content, meta = tresc("Nowe zadanie")
    assert await _dolacz_do_trwajacego(database, conversation_id, content, meta, []) is None


async def test_zadanie_z_kilkoma_wiadomosciami_dostaje_je_wszystkie(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    content, meta = tresc("Druga część polecenia")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz == {"run_id": str(run_id), "dolaczona": True}
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)
    from support.run_setup import calls

    prompt = calls(log)[-1]["prompt"]
    assert "Zamień na PNG" in prompt and "Druga część polecenia" in prompt
    assert prompt.index("Zamień na PNG") < prompt.index("Druga część polecenia")


async def test_druga_rozmowa_dziala_obok_zajetej(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Zajęta rozmowa nie blokuje innej: głos w trakcie pracy rusza właśnie w nowej rozmowie."""
    _settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    await ustaw_status(database, run_id, "running")
    from nexus_agent.db import Conversation

    druga = Conversation(id=uuid.uuid4())
    async with database.session() as session:
        session.add(druga)
    content, meta = tresc("Porozmawiajmy")
    assert await _dolacz_do_trwajacego(database, druga.id, content, meta, []) is None
    drugi_run = await add_run(database, druga.id, "Porozmawiajmy")
    assert drugi_run != run_id


async def test_stan_dopisku_nie_cofa_sie(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Spóźniony zapis „przekazana” nie cofa „odebrana” — inaczej odebrany dopisek wróciłby
    w następnym zadaniu. Wyścig wyszedł, gdy atrapa CLI oddała echo szybciej niż zapis w bazie."""
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(tmp_path, monkeypatch, "text")
    await ustaw_status(database, run_id, "running")
    content, meta = tresc("Szybkie echo")
    odpowiedz = await _dolacz_do_trwajacego(database, conversation_id, content, meta, [])
    assert odpowiedz is not None
    runner = AgentRunner(settings, database)
    await runner._ustaw_stan_dopisku(odpowiedz["dopisek"], follow_ups.ODEBRANA)
    await runner._ustaw_stan_dopisku(odpowiedz["dopisek"], follow_ups.PRZEKAZANA)
    zapisane = {wiadomosc.id: wiadomosc for wiadomosc in await wiadomosci(database, conversation_id)}
    assert follow_ups.stan(zapisane[odpowiedz["dopisek"]]) == follow_ups.ODEBRANA
    assert follow_ups.naprzod(follow_ups.OCZEKUJE, follow_ups.PRZEKAZANA)
    assert not follow_ups.naprzod(follow_ups.ODEBRANA, follow_ups.PRZEKAZANA)
