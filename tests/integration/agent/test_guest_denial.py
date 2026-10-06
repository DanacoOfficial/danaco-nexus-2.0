"""Odmowa kroku ``browser_*`` dla konta próbnego trafia do czatu jako pole ``data`` (przycisk „Zobacz plany”).

Runner dopisuje ``data`` do zdarzenia ``tool.finished``, a historia rozmowy (``build_turns``)
odtwarza je z zapisanych wyników narzędzi, więc przycisk wraca po odświeżeniu czatu.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from sqlalchemy import select
from support.run_setup import events, prepare

from nexus_agent.engine.runner import AgentRunner, dane_odmowy
from nexus_agent_api.conversations import build_turns
from nexus_agent.db import Message, Run, ToolCall

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX")

ODMOWA = {"kod": "gosc", "plany": "/m/plan"}


def _blok(wynik: object, *, blad: bool = False) -> dict[str, object]:
    return {
        "type": "tool_result",
        "tool_use_id": "t1",
        "content": [{"type": "text", "text": json.dumps(wynik)}],
        "is_error": blad,
    }


def test_dane_odmowy_tylko_z_kodem_goscia_i_bez_reszty_wyniku() -> None:
    odmowa = {"summary": "s", "result": {"kod": "gosc", "blad": "tekst", "plany": "/m/plan", "inne": 1}}
    assert dane_odmowy(_blok(odmowa)) == ODMOWA
    assert dane_odmowy(_blok({"summary": "s", "result": {"kod": "inny", "plany": "/m/plan"}})) is None
    assert dane_odmowy(_blok({"summary": "s", "result": {"adres": "https://a.pl"}})) is None
    assert dane_odmowy(_blok({"summary": "s"})) is None
    assert dane_odmowy({"type": "tool_result", "content": "to nie jest JSON"}) is None
    assert dane_odmowy({"type": "tool_result", "content": [{"type": "text", "text": "[1, 2]"}]}) is None


async def test_krok_browser_dla_goscia_niesie_dane_w_zdarzeniu_i_historii(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "przegladarka-gosc"
    )
    await AgentRunner(settings, database).execute(run_id)
    zdarzenia = await events(database, run_id)
    zakonczony = next(e.data for e in zdarzenia if e.type == "tool.finished")
    assert zakonczony["name"] == "browser_open"
    assert zakonczony["data"] == ODMOWA
    assert zakonczony["summary"].startswith("Przeglądarka agenta jest dostępna")

    async with database.session() as session:
        run = await session.get(Run, run_id)
        wiadomosci = list(
            (
                await session.scalars(
                    select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
                )
            ).all()
        )
        wywolania = {
            wywolanie.tool_use_id: wywolanie
            for wywolanie in (await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))).all()
        }
    assert run is not None and run.status == "done", run.error if run else ""
    tury = build_turns(wiadomosci, {}, wywolania, {run_id: run})
    pozycje = [item for tura in tury if tura["type"] == "assistant" for item in tura["items"]]
    krok = next(item for item in pozycje if item["kind"] == "tool")
    assert krok["name"] == "browser_open" and krok["data"] == ODMOWA
