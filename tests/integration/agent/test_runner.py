"""Testy przebiegu agenta przez Claude Code CLI (atrapa ``tests/fake_claude.py``).

Atrapa wypisuje zdarzenia w formacie ``stream-json`` i uruchamia prawdziwy
serwer MCP narzędzi, więc testy obejmują całą ścieżkę: kolejkę → CLI → MCP
→ narzędzie → zapis plików, historii i zdarzeń.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import stat
import sys
import uuid
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from conftest import render_text_image, write_image
from sqlalchemy import delete, select, update

from nexus.agent.runner import (
    ALLOWED_TOOLS,
    RATE_LIMIT_KEY,
    AgentRunner,
    build_command,
    friendly_error,
    parse_tool_result,
    strip_images,
    tool_display_name,
)
from nexus.config import Settings
from nexus.db import (
    ADMIN_OWNER,
    Conversation,
    Database,
    Message,
    Run,
    RunEvent,
    Setting,
    StoredFile,
    ToolCall,
    utcnow,
)
from nexus.platnosci import kredyty
from nexus.platnosci.kredyty import RuchKredytow
from nexus.storage import FileStorage
from nexus.tools import registry
from nexus.worker import Worker, recover_stale_runs, zwolnij_sesje_bez_kredytow

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX")

FAKE_CLAUDE = Path(__file__).with_name("fake_claude.py")


def make_fake_cli(directory: Path) -> Path:
    """Plik wykonywalny ``claude`` uruchamiający atrapę interpreterem testów."""
    script = directory / "claude"
    script.write_text(f"#!/bin/sh\nexec '{sys.executable}' '{FAKE_CLAUDE}' \"$@\"\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return script


async def prepare(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scenario: str = "tool", database_url: str | None = None
) -> tuple[Settings, Database, uuid.UUID, uuid.UUID, str, Path]:
    data_dir = tmp_path / "data"
    url = database_url or f"sqlite+aiosqlite:///{(tmp_path / 'agent.db').as_posix()}"
    profile = tmp_path / "profil" / "claude"
    profile.mkdir(parents=True)
    (profile / "oauth-token").write_text("token-testowy\n", encoding="utf-8")
    log = tmp_path / "claude-calls.jsonl"
    # Serwer MCP (proces potomny atrapy CLI) czyta konfigurację ze środowiska.
    monkeypatch.setenv("NEXUS_DATABASE_URL", url)
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("FAKE_CLAUDE_SCENARIO", scenario)
    monkeypatch.setenv("FAKE_CLAUDE_LOG", str(log))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "nie-powinien-trafic-do-cli")
    settings = Settings(
        data_dir=data_dir,
        database_url=url,
        claude_bin=str(make_fake_cli(tmp_path)),
        claude_profile_dir=profile,
        run_timeout_minutes=5,
        # Tu sprawdzamy przebieg agenta, a nie piaskownicę: atrapa CLI jest skryptem
        # w katalogu tymczasowym i pisze obok siebie dziennik wywołań, więc w zamkniętej
        # przestrzeni montowań nie miałaby jak działać. Piaskownicę sprawdza
        # `test_piaskownica.py`, a jej wpięcie w polecenie — `test_polecenie_cli_*` niżej.
        agent_piaskownica=False,
    )
    database = Database(url)
    await database.create_schema()
    storage = FileStorage(settings.files_dir)
    image_path = write_image(tmp_path / "skan.jpg", render_text_image(dpi=60))
    with image_path.open("rb") as handle:
        file_id, relative, size, digest = storage.save_stream(handle, "skan.jpg", 10**8)
    conversation = Conversation(id=uuid.uuid4())
    async with database.session() as session:
        session.add(conversation)
        await session.flush()
        session.add(
            StoredFile(
                id=file_id,
                conversation_id=conversation.id,
                origin="upload",
                name="skan.jpg",
                mime="image/jpeg",
                size=size,
                sha256=digest,
                storage_path=relative,
            )
        )
    run_id = await add_run(database, conversation.id, f"Zamień na PNG\nfile_id: {file_id}")
    return settings, database, conversation.id, run_id, str(file_id), log


async def add_run(database: Database, conversation_id: uuid.UUID, text: str) -> uuid.UUID:
    run = Run(conversation_id=conversation_id)
    async with database.session() as session:
        session.add(run)
        await session.flush()
        session.add(
            Message(
                conversation_id=conversation_id,
                run_id=run.id,
                role="user",
                kind="user",
                content=[{"type": "text", "text": text}],
                meta={"text": text},
            )
        )
    return run.id


def calls(log: Path) -> list[dict]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


async def events(database: Database, run_id: uuid.UUID) -> list[RunEvent]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id))
            ).all()
        )


async def test_cli_run_with_mcp_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, file_id, log = await prepare(tmp_path, monkeypatch)
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
        messages = (
            await session.scalars(
                select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
            )
        ).all()
        call = await session.scalar(select(ToolCall).where(ToolCall.run_id == run_id))
        results = (await session.scalars(select(StoredFile).where(StoredFile.origin == "result"))).all()
        conversation = await session.get(Conversation, conversation_id)
    assert run is not None and run.status == "done", run.error if run else ""
    assert run.usage["input_tokens"] == 120 and run.usage["num_turns"] == 2
    assert [m.kind for m in messages] == [
        "user",
        "assistant",
        "assistant",
        "assistant",
        "tool_results",
        "assistant",
    ]
    assert messages[3].content[0]["name"] == "create_archive"
    stored_result = messages[4].content[0]
    assert all(part.get("type") != "image" for part in stored_result["content"])
    assert call is not None and call.name == "create_archive" and call.status == "done"
    assert len(results) == 1 and results[0].name.endswith(".zip")
    assert results[0].conversation_id == conversation_id and results[0].run_id == run_id
    assert call.output_file_ids == [str(results[0].id)]
    assert conversation is not None and conversation.claude_session_id

    types = [event.type for event in await events(database, run_id)]
    assert types[0] == "run.started" and types[-1] == "run.completed"
    for expected in (
        "thinking.delta",
        "text.block",
        "text.delta",
        "tool.pending",
        "tool.started",
        "tool.finished",
    ):
        assert expected in types, expected
    finished = next(e for e in await events(database, run_id) if e.type == "tool.finished")
    assert finished.data["name"] == "create_archive" and finished.data["files"][0]["id"] == str(results[0].id)

    (invocation,) = calls(log)
    args = invocation["args"]
    assert invocation["token"] == "token-testowy" and not invocation["api_key_present"]
    # Każde konto Nexusa ma własny katalog konfiguracji CLI i katalog sesji (G16).
    konto = f"k{ADMIN_OWNER.hex}"
    assert invocation["config_dir"] == str(settings.claude_profile_dir / "konta" / konto)
    assert invocation["project_dir_name"] == konto
    assert args[args.index("--session-id") + 1] == conversation.claude_session_id
    assert "--resume" not in args and "--strict-mcp-config" in args
    assert f"file_id: {file_id}" in invocation["prompt"]


async def test_second_run_resumes_cli_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    runner = AgentRunner(settings, database)
    await runner.execute(run_id)
    async with database.session() as session:
        session_id = (await session.get(Conversation, conversation_id)).claude_session_id
    # Zapis sesji tworzy CLI; atrapa go nie tworzy, więc symulujemy go w profilu.
    session_file = settings.claude_profile_dir / "projects" / "-dane-agent" / f"{session_id}.jsonl"
    session_file.parent.mkdir(parents=True)
    session_file.write_text("{}\n", encoding="utf-8")
    second = await add_run(database, conversation_id, "Dziękuję, a teraz streść dokument.")
    await runner.execute(second)
    first_call, second_call = calls(log)
    assert second_call["args"][second_call["args"].index("--resume") + 1] == session_id
    assert "--session-id" not in second_call["args"]
    assert "[Wcześniejsza część" not in second_call["prompt"]
    assert first_call["prompt"].startswith("Zamień na PNG")


async def test_lost_cli_session_starts_new_one_with_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    runner = AgentRunner(settings, database)
    await runner.execute(run_id)
    second = await add_run(database, conversation_id, "Co było w poprzedniej odpowiedzi?")
    await runner.execute(second)
    first_call, second_call = calls(log)
    first_id = first_call["args"][first_call["args"].index("--session-id") + 1]
    second_id = second_call["args"][second_call["args"].index("--session-id") + 1]
    assert first_id != second_id
    assert second_call["prompt"].startswith("[Wcześniejsza część tej rozmowy")
    assert "Gotowe – plik PNG" in second_call["prompt"]
    assert second_call["prompt"].rstrip().endswith("Co było w poprzedniej odpowiedzi?")


@pytest.mark.parametrize(
    ("scenario", "message"),
    # Komunikat trafia do użytkownika, więc nie może wymieniać silnika ani stanu jego kont.
    [("auth", "Usługa jest chwilowo niedostępna"), ("crash", "Zadanie nie zostało ukończone")],
)
async def test_cli_failures_mark_run_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scenario: str, message: str
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, scenario
    )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed"
    assert message in run.error
    assert (await events(database, run_id))[-1].type == "run.failed"


async def test_cancel_kills_cli_process_group(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    przed = set(asyncio.all_tasks())
    task = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
    await asyncio.wait_for(task, 30)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "cancelled"
    assert (await events(database, run_id))[-1].type == "run.cancelled"
    # Bieg nie zostawia po sobie zadań w połowie sprzątania. Samo `cancel()` niczego nie
    # kończy, a obserwator anulowania jest wtedy w sesji bazy i ma jeszcze wycofać
    # transakcję. Niezebrane zadanie potrafiło zawiesić zamykanie pętli — a że pętlę
    # zamyka fikstura pytest-asyncio zaraz po teście, wieszało to cały przebieg testów
    # i bramkę wydania. Sprawdzamy więc nie tylko wynik biegu, ale i to, co po nim zostało.
    zostale = [zadanie for zadanie in asyncio.all_tasks() - przed if not zadanie.done()]
    assert zostale == [], f"bieg zostawił niedokończone zadania: {zostale}"


async def test_przebieg_usuniety_z_bazy_zatrzymuje_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Usunięcie konta kasuje rozmowy i przebiegi wprost w bazie. Bez wiersza przebiegu
    # agent nie widział prośby o anulowanie i pracował (z procesami w tle) do limitu czasu.
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    przed = set(asyncio.all_tasks())
    task = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    async with database.session() as session:
        await session.execute(delete(RunEvent).where(RunEvent.run_id == run_id))
        await session.execute(delete(Run).where(Run.id == run_id))
    await asyncio.wait_for(task, 30)
    async with database.session() as session:
        assert await session.get(Run, run_id) is None
    zostale = [zadanie for zadanie in asyncio.all_tasks() - przed if not zadanie.done()]
    assert zostale == [], f"bieg zostawił niedokończone zadania: {zostale}"


async def test_anulowany_przebieg_placi_za_niedokonczona_ture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Zużycie znał dopiero wynik tury, więc anulowanie w jej trakcie kosztowało tylko opłatę
    # minimalną. Odpowiedź modelu przysłana przez CLI dwa razy liczy się raz.
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "zuzycie"
    )
    await kredyty.przydziel(database, ADMIN_OWNER, 1_000, "test")
    task = asyncio.create_task(AgentRunner(settings, database).execute(run_id))
    for _ in range(100):
        if log.exists():
            break
        await asyncio.sleep(0.1)
    await asyncio.sleep(1.5)
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
    await asyncio.wait_for(task, 30)
    async with database.session() as session:
        zmiany = (
            await session.scalars(select(RuchKredytow.zmiana).where(RuchKredytow.run_id == run_id))
        ).all()
    # 80 tys. żetonów wejścia to 80 kredytów, 4 tys. wyjścia — 20.
    assert list(zmiany) == [-100]


async def test_przebieg_zatrzymany_gdy_koncza_sie_kredyty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "zuzycie"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2})
    await kredyty.przydziel(database, ADMIN_OWNER, 50, "test")
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.powod_konca == "kredyty"
    assert "Skończyły się kredyty" in run.error and "24 h" in run.error
    # Koszt (100) przekroczył saldo (50): schodzi tyle, ile było — konto nie ma długu.
    assert (await kredyty.stan(database, ADMIN_OWNER)).saldo == 0


async def test_bezczynny_agent_zatrzymany_razem_z_procesami(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2, "run_idle_s": 1})
    await kredyty.przydziel(database, ADMIN_OWNER, 1_000, "test")
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.powod_konca == "bezczynnosc"
    assert "Agent nie pracował od 1 min" in run.error


async def test_bezczynnosc_po_wyniku_konczy_prace_w_tle_bez_bledu(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Odpowiedź gotowa, w tle został tylko np. serwer podglądu: to koniec pracy, nie awaria.
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "tlo"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2, "run_idle_s": 1})
    await kredyty.przydziel(database, ADMIN_OWNER, 1_000, "test")
    await asyncio.wait_for(AgentRunner(settings, database).execute(run_id), 30)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done" and run.powod_konca == "bezczynnosc"
    assert run.error == ""


async def test_stan_pracy_skasowany_po_dobie_bez_doladowania(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, _run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    teraz = utcnow()

    async def zatrzymana(wlasciciel: uuid.UUID, sesja: str, godzin_temu: int) -> uuid.UUID:
        rozmowa = Conversation(id=uuid.uuid4(), owner_id=wlasciciel, claude_session_id=sesja)
        przebieg = Run(
            id=uuid.uuid4(),
            conversation_id=rozmowa.id,
            status="failed",
            powod_konca="kredyty",
            created_at=teraz - timedelta(hours=godzin_temu + 1),
            finished_at=teraz - timedelta(hours=godzin_temu),
        )
        async with database.session() as session:
            session.add(rozmowa)
            await session.flush()
            session.add(przebieg)
        katalog = settings.claude_profile_dir / "projects" / "p"
        (katalog / sesja / "subagents").mkdir(parents=True)
        (katalog / f"{sesja}.jsonl").write_text("{}\n", encoding="utf-8")
        return przebieg.id

    bez_kredytow = await zatrzymana(uuid.uuid4(), "s-bez", 25)
    doladowana = await zatrzymana(ADMIN_OWNER, "s-dol", 25)
    swieza = await zatrzymana(uuid.uuid4(), "s-swieza", 2)
    kontynuowana = await zatrzymana(uuid.uuid4(), "s-dalej", 25)
    await kredyty.przydziel(database, ADMIN_OWNER, 100, "test")
    async with database.session() as session:
        # Nowa wiadomość po zatrzymaniu: użytkownik doładował konto i pracuje dalej.
        rozmowa_dalej = await session.scalar(select(Run.conversation_id).where(Run.id == kontynuowana))
        session.add(Run(conversation_id=rozmowa_dalej, status="done", created_at=teraz))

    assert await zwolnij_sesje_bez_kredytow(settings, database) == 1
    katalog = settings.claude_profile_dir / "projects" / "p"
    assert not (katalog / "s-bez.jsonl").exists() and not (katalog / "s-bez").exists()
    assert all((katalog / f"{sesja}.jsonl").exists() for sesja in ("s-dol", "s-swieza", "s-dalej"))
    async with database.session() as session:
        powody = {
            przebieg: (await session.get(Run, przebieg)).powod_konca  # type: ignore[union-attr]
            for przebieg in (bez_kredytow, doladowana, swieza, kontynuowana)
        }
    assert powody == {
        bez_kredytow: "kredyty_sesja_usunieta",
        doladowana: "kredyty_doladowane",
        swieza: "kredyty",
        kontynuowana: "kredyty_doladowane",
    }


def test_command_uses_whitelist_and_resume(tmp_path: Path) -> None:
    settings = Settings(
        claude_model="claude-opus-5", claude_fallback_model="claude-sonnet-5", claude_effort="high"
    )
    command = build_command(settings, tmp_path / "mcp.json", "abc", resume=True)
    assert (
        command[command.index("--allowed-tools") + 1 : command.index("--allowed-tools") + 3] == ALLOWED_TOOLS
    )
    assert "Bash" in command[command.index("--disallowed-tools") :]
    assert command[command.index("--resume") + 1] == "abc"
    assert command[command.index("--fallback-model") + 1] == "claude-sonnet-5"
    assert command[command.index("--effort") + 1] == "high"
    voice = build_command(settings, tmp_path / "mcp.json", "abc", resume=True, voice=True)
    assert voice[voice.index("--effort") + 1] == "low"
    assert "-p" in command and "stream-json" in command


def test_tool_result_helpers() -> None:
    payload = {
        "summary": "Skonwertowano 1 plik",
        "result": {},
        "output_files": [{"file_id": "f1", "name": "a.png", "mime": "image/png", "size_bytes": 10}],
    }
    block = {
        "type": "tool_result",
        "content": [{"type": "text", "text": json.dumps(payload)}, {"type": "image"}],
    }
    summary, files = parse_tool_result(block)
    assert summary == "Skonwertowano 1 plik"
    assert files == [{"id": "f1", "name": "a.png", "mime": "image/png", "size": 10}]
    assert parse_tool_result({"is_error": True, "content": "Błąd: brak pliku"}) == ("brak pliku", [])
    assert strip_images(block["content"])[1] == {"type": "text", "text": "[podgląd obrazu]"}
    assert tool_display_name("mcp__nexus__ocr_documents") == "ocr_documents"
    przeciazenie = friendly_error("Claude AI usage limit reached|1760000000")
    assert "przeciążona" in przeciazenie and "claude" not in przeciazenie.lower()


@pytest.mark.parametrize("name", registry.names())
def test_tool_names_are_valid_for_mcp(name: str) -> None:
    assert re.fullmatch(r"[a-z][a-z0-9_]{1,63}", name)


# --- podagenci, tryby rozmów, wiele sesji ----------------------------------------------------


async def test_subagents_become_nested_events(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "agents"
    )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
        tool_calls = {
            call.tool_use_id: call
            for call in (await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))).all()
        }
        results = (await session.scalars(select(StoredFile).where(StoredFile.origin == "result"))).all()
        messages = (
            await session.scalars(
                select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
            )
        ).all()
        limits = await session.get(Setting, RATE_LIMIT_KEY)
    assert run is not None and run.status == "done", run.error if run else ""
    # Dwie tury CLI (podagent w tle) – zużycie jest sumą obu wyników.
    assert run.usage["input_tokens"] == 240 and run.usage["num_turns"] == 4
    assert set(tool_calls) == {"toolu_a1", "toolu_a2", "toolu_s1"}
    first, second, nested = tool_calls["toolu_a1"], tool_calls["toolu_a2"], tool_calls["toolu_s1"]
    assert first.name == second.name == "podagent" and nested.name == "create_archive"
    assert first.status == "done" and first.summary == "Plik PNG gotowy."
    assert second.status == "done" and second.summary == "Dokument to umowa o świadczenie usług."
    # Plik z narzędzia podagenta trafia też do wywołania podagenta (historia rozmowy).
    assert len(results) == 1 and first.output_file_ids == [str(results[0].id)] == nested.output_file_ids
    assert limits is not None and json.loads(limits.value)["status"] == "allowed"

    stored = [block for message in messages if message.kind == "assistant" for block in message.content]
    assert [block["name"] for block in stored if block["type"] == "tool_use"] == ["podagent", "podagent"]
    # Tekst podagentów nie trafia do historii rozmowy głównej.
    texts = " ".join(block.get("text", "") for block in stored)
    assert "Zamieniam skan" not in texts and "Gotowe – plik PNG" in texts

    evts = await events(database, run_id)
    started = [e.data for e in evts if e.type == "tool.started"]
    assert started[0]["agent"] == {
        "description": "Konwersja skanu",
        "subagent_type": "pomocnik",
        "background": False,
    }
    assert started[1]["agent"]["background"] is True
    assert next(d for d in started if d["tool_use_id"] == "toolu_s1")["parent_tool_use_id"] == "toolu_a1"
    nested_text = [e.data for e in evts if e.type == "text.delta" and e.data.get("parent_tool_use_id")]
    assert {d["parent_tool_use_id"] for d in nested_text} == {"toolu_a1", "toolu_a2"}
    progress = [e.data for e in evts if e.type == "tool.progress" and e.data.get("tool_use_id") == "toolu_a2"]
    assert [d["text"] for d in progress] == ["Pracuje w tle…", "Czytam dokument"]
    finished = {e.data["tool_use_id"]: e.data for e in evts if e.type == "tool.finished"}
    assert finished["toolu_s1"]["parent_tool_use_id"] == "toolu_a1"
    assert finished["toolu_a1"]["files"][0]["id"] == str(results[0].id)
    # Stan limitów kont silnika nie może dotrzeć do użytkownika żadnym zdarzeniem.
    notices = [e.data["text"] for e in evts if e.type == "notice"]
    assert not any("limitu" in tekst or "Claude" in tekst for tekst in notices)
    assert "ToolSearch" not in {d["name"] for d in started}

    (invocation,) = calls(log)
    args = invocation["args"]
    agents = json.loads(invocation["pliki"]["--agents"])
    assert "Agent" not in agents["pomocnik"]["tools"]
    assert "mcp__nexus__create_archive" in agents["pomocnik"]["tools"]
    assert "--forward-subagent-text" in args
    assert args[args.index("--tools") + 1] == "ToolSearch,Agent,Workflow,WebSearch,WebFetch"


async def test_code_mode_runs_in_project_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    project = settings.kod_dir / "sklep"
    project.mkdir(parents=True)
    async with database.session() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(meta={"mode": "code", "workspace": "sklep"})
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done", run.error
    (invocation,) = calls(log)
    args = invocation["args"]
    assert Path(invocation["cwd"]).resolve() == project.resolve()
    assert invocation["git_author"] == settings.kod_git_name
    assert args[args.index("--permission-mode") + 1] == "acceptEdits"
    assert "--add-dir" not in args
    assert "sesja programistyczna" in invocation["pliki"]["--append-system-prompt-file"]
    assert "Bash" in args[args.index("--tools") + 1].split(",")

    # Usunięty projekt: zadanie kończy się czytelnym błędem.
    project.rmdir()
    second = await add_run(database, conversation_id, "Dalej")
    await AgentRunner(settings, database).execute(second)
    async with database.session() as session:
        failed = await session.get(Run, second)
    assert failed is not None and failed.status == "failed" and "sklep" in failed.error


async def test_code_mode_refuses_project_of_another_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Rozmowa konta klienta nie uruchomi agenta w projekcie właściciela instalacji."""
    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    (settings.kod_dir / "sklep").mkdir(parents=True)
    async with database.session() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(meta={"mode": "code", "workspace": "sklep"}, owner_id=uuid.uuid4())
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and "sklep" in run.error
    assert not log.exists(), "agent nie może wystartować w cudzym projekcie"


async def test_worker_runs_sessions_in_parallel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, _conversation_id, first_run, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "sleep"
    )
    monkeypatch.setenv("FAKE_CLAUDE_SLEEP", "2")
    run_ids = [first_run]
    for index in range(3):
        conversation = Conversation(id=uuid.uuid4(), title=f"Sesja {index}")
        async with database.session() as session:
            session.add(conversation)
        run_ids.append(await add_run(database, conversation.id, "Zadanie w tle"))
    worker = Worker(settings.model_copy(update={"worker_concurrency": 4}), database)
    loop = asyncio.create_task(worker.run())
    try:
        for _ in range(300):
            async with database.session() as session:
                statuses = (await session.scalars(select(Run.status).where(Run.id.in_(run_ids)))).all()
            if all(value == "done" for value in statuses):
                break
            await asyncio.sleep(0.1)
    finally:
        worker.stop()
        await asyncio.wait_for(loop, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        runs = (await session.scalars(select(Run).where(Run.id.in_(run_ids)))).all()
    await check.close()
    assert [run.status for run in runs] == ["done"] * 4
    # Wszystkie cztery sesje trwały jednocześnie (każda ~2 s).
    assert max(run.started_at for run in runs) < min(run.finished_at for run in runs)


async def test_restart_procesu_roboczego_wznawia_przebieg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Wydanie restartuje proces roboczy: przebieg wraca do kolejki, a nowy proces kontynuuje
    # tę samą rozmowę poleceniem wznowienia, z limitem czasu liczonym od pierwszego startu.
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    worker = Worker(settings.model_copy(update={"worker_stop_grace_s": 0}), database)
    loop = asyncio.create_task(worker.run())
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    worker.stop()
    await asyncio.wait_for(loop, 30)
    baza = Database(settings.database_url)
    async with baza.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "queued" and run.wznowienia == 1
    pierwszy_start = run.started_at
    assert "run.failed" not in [event.type for event in await events(baza, run_id)]

    monkeypatch.setenv("FAKE_CLAUDE_SCENARIO", "text")
    nastepny = Worker(settings, baza)
    petla = asyncio.create_task(nastepny.run())
    try:
        for _ in range(200):
            async with baza.session() as session:
                if await session.scalar(select(Run.status).where(Run.id == run_id)) == "done":
                    break
            await asyncio.sleep(0.1)
    finally:
        nastepny.stop()
        await asyncio.wait_for(petla, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        run = await session.get(Run, run_id)
    await check.close()
    assert run is not None and run.status == "done" and run.started_at == pierwszy_start
    wywolania = [json.loads(wiersz) for wiersz in log.read_text(encoding="utf-8").splitlines()]
    assert len(wywolania) == 2 and "przerwana restartem serwera" in wywolania[-1]["prompt"]


async def test_wyczerpane_wznowienia_koncza_przebieg_bledem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    worker = Worker(settings.model_copy(update={"worker_stop_grace_s": 0, "run_resume_max": 0}), database)
    loop = asyncio.create_task(worker.run())
    for _ in range(100):
        if any(event.type == "text.delta" for event in await events(database, run_id)):
            break
        await asyncio.sleep(0.1)
    worker.stop()
    await asyncio.wait_for(loop, 30)
    check = Database(settings.database_url)
    async with check.session() as session:
        run = await session.get(Run, run_id)
        final = await session.scalar(
            select(RunEvent.type).where(RunEvent.run_id == run_id).order_by(RunEvent.id.desc()).limit(1)
        )
    await check.close()
    assert run is not None and run.status == "failed" and "przerwane" in run.error
    assert final == "run.failed"


async def test_odzyskiwanie_po_awarii_wznawia_tylko_cudze_przebiegi(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, _run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    dawno = utcnow() - timedelta(minutes=10)

    async def trwajacy(worker_id: str, wznowienia: int) -> uuid.UUID:
        rozmowa = Conversation(id=uuid.uuid4())
        wpis = Run(
            id=uuid.uuid4(),
            conversation_id=rozmowa.id,
            status="running",
            worker_id=worker_id,
            heartbeat_at=dawno,
            wznowienia=wznowienia,
        )
        async with database.session() as session:
            session.add(rozmowa)
            await session.flush()
            session.add(wpis)
        return wpis.id

    cudzy = await trwajacy("inny:1", 0)
    wlasny = await trwajacy("ten:2", 0)
    wyczerpany = await trwajacy("inny:1", 3)
    assert await recover_stale_runs(database, "ten:2", 3) == 2
    stany = {}
    async with database.session() as session:
        for przebieg in (cudzy, wlasny, wyczerpany):
            wpis = await session.get(Run, przebieg)
            assert wpis is not None
            stany[przebieg] = (wpis.status, wpis.wznowienia)
    # Własny przebieg żyje (spóźniony sygnał życia nie może dać drugiego wykonania).
    assert stany == {cudzy: ("queued", 1), wlasny: ("running", 0), wyczerpany: ("failed", 3)}


async def test_limit_czasu_liczony_od_pierwszego_startu(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    async with database.session() as session:
        await session.execute(
            update(Run)
            .where(Run.id == run_id)
            .values(started_at=utcnow() - timedelta(hours=25), wznowienia=1)
        )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and "limit czasu" in run.error
    assert not log.exists(), "przebieg po limicie nie może już uruchomić CLI"


# --- piaskownica w poleceniu CLI ----------------------------------------------------------


def test_polecenie_cli_jest_owiniete_w_piaskownice(tmp_path: Path) -> None:
    """Domyślnie proces CLI startuje w zamkniętej przestrzeni montowań, nie wprost."""
    from nexus.agent import piaskownica

    if not piaskownica.dostepna():
        pytest.skip("bwrap niedostępny")
    projekt = tmp_path / "projekt"
    projekt.mkdir()
    owiniete = piaskownica.polecenie(
        piaskownica.znajdz_bwrap(), ["claude", "-p"], cwd=projekt, zapis=(projekt,)
    )
    assert owiniete[0].endswith("bwrap")
    assert owiniete[-2:] == ["claude", "-p"]
    assert "--unshare-all" in owiniete
    assert str(projekt) in owiniete


def test_piaskownica_domyslnie_bez_sieci_hosta(tmp_path: Path) -> None:
    """KR-2: bez ``--share-net`` pętla zwrotna serwera (API, Qdrant, chmura) jest poza zasięgiem."""
    from nexus.agent import piaskownica

    domyslne = piaskownica.polecenie("bwrap", ["claude", "-p"], cwd=tmp_path, zapis=(tmp_path,))
    assert "--unshare-all" in domyslne and "--share-net" not in domyslne
    awaryjne = piaskownica.polecenie("bwrap", ["claude", "-p"], cwd=tmp_path, zapis=(tmp_path,), siec=True)
    assert "--share-net" in awaryjne


def test_lacze_daje_procesowi_posrednika_zamiast_sieci_hosta(tmp_path: Path) -> None:
    """Jedna droga dla CLI, terminala Kod i run_program: katalog łącza, zmienne proxy, przekaźnik."""
    from nexus.agent import piaskownica, posrednik_sieci

    with posrednik_sieci.Lacze() as lacze:
        owiniete = piaskownica.polecenie(
            "bwrap",
            ["claude", "-p"],
            cwd=tmp_path,
            zapis=(tmp_path,),
            srodowisko_procesu={"PATH": "/usr/bin", "HTTPS_PROXY": "http://obcy:8080"},
            posrednik=lacze,
        )
        with pytest.raises(ValueError, match="wykluczają"):
            piaskownica.polecenie(
                "bwrap", ["true"], cwd=tmp_path, zapis=(tmp_path,), siec=True, posrednik=lacze
            )
    assert "--share-net" not in owiniete
    zmienne = {owiniete[i + 1]: owiniete[i + 2] for i, czesc in enumerate(owiniete) if czesc == "--setenv"}
    assert zmienne["HTTPS_PROXY"] == zmienne["HTTP_PROXY"] == "http://127.0.0.1:3128", "przekaźnik wygrywa"
    assert zmienne["NO_PROXY"] == "localhost,127.0.0.1,::1"
    assert str(lacze.katalog) in owiniete, "katalog z gniazdem pośrednika zamontowany do zapisu"
    # Najpierw przekaźnik, potem program z niezmienionymi argumentami.
    koniec = owiniete[owiniete.index("--") + 1 :]
    if koniec[0] == piaskownica.PRLIMIT:
        # Twardy limit zrzutu pamięci obejmuje przekaźnik i program.
        assert koniec[1:3] == ["--core=0:0", "--"]
        koniec = koniec[3:]
    assert koniec[0] == posrednik_sieci.POWLOKA and "przekaznik.py" in koniec[2]
    assert koniec[-2:] == ["claude", "-p"]


def test_siec_hosta_tylko_na_wyrazne_zadanie() -> None:
    """``NEXUS_PIASKOWNICA_SIEC=host`` to wyjście awaryjne; literówka nie otwiera pętli zwrotnej."""
    from nexus.agent.runner import siec_hosta

    assert siec_hosta(Settings()) is False
    assert siec_hosta(Settings(piaskownica_siec=" Host ")) is True
    assert siec_hosta(Settings(piaskownica_siec="hosta")) is False


def test_ustawienie_wylacza_piaskownice_w_przebiegu() -> None:
    """Wyłącznik jest świadomą decyzją operatora, nie stanem domyślnym."""
    from nexus.agent.runner import piaskownica_wlaczona

    assert piaskownica_wlaczona(Settings(agent_piaskownica=False)) is False


# --- piaskownica zamknięta przy awarii ----------------------------------------------------


@pytest.fixture
def bwrap_nie_dziala(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Atrapa ``bwrap``, która nie uruchamia procesu — jak przy zablokowanych przestrzeniach nazw.

    Sprawność ``bwrap`` jest zapamiętana w procesie, więc pamięć czyścimy przed testem i po nim,
    póki atrapa stoi jeszcze w ``PATH`` — inaczej jej wynik widziałyby kolejne testy.
    """
    from nexus.agent import piaskownica

    katalog = tmp_path / "atrapa-bwrap"
    katalog.mkdir()
    atrapa = katalog / "bwrap"
    atrapa.write_text(
        "#!/bin/sh\necho 'bwrap: setting up uid map: Permission denied' >&2\nexit 1\n", encoding="utf-8"
    )
    atrapa.chmod(atrapa.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{katalog}{os.pathsep}{os.environ.get('PATH', os.defpath)}")
    piaskownica.dostepna.cache_clear()
    try:
        yield atrapa
    finally:
        piaskownica.dostepna.cache_clear()


async def konto_klienta(database: Database, conversation_id: uuid.UUID) -> uuid.UUID:
    """Rozmowa przechodzi na nowe konto klienta portalu; zwraca jego identyfikator."""
    klient = uuid.uuid4()
    async with database.session() as session:
        await session.execute(
            update(Conversation).where(Conversation.id == conversation_id).values(owner_id=klient)
        )
    return klient


async def test_niedzialajacy_bwrap_konto_klienta_odmawia_pracy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bwrap_nie_dziala: Path
) -> None:
    """Niedziałający ``bwrap`` nie może dać agentowi konta klienta całego dysku serwera.

    Wcześniej proces roboczy zapisywał ostrzeżenie i uruchamiał CLI wprost: agent klienta
    widział kod Nexusa, cudze projekty i zapisy sesji wszystkich kont. Teraz zadanie kończy
    się czytelną odmową, zanim cokolwiek ruszy, i nie zdejmuje kredytów.
    """
    from nexus.agent import piaskownica
    from nexus.agent.runner import BrakPiaskownicy
    from nexus.platnosci import kredyty

    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    settings = settings.model_copy(update={"agent_piaskownica": True})
    assert piaskownica.znajdz_bwrap() == str(bwrap_nie_dziala)
    assert piaskownica.dostepna() is False
    klient = await konto_klienta(database, conversation_id)
    await kredyty.przydziel(database, klient, 10, "plan")

    await AgentRunner(settings, database).execute(run_id)

    odmowa = str(BrakPiaskownicy())
    async with database.session() as session:
        run = await session.get(Run, run_id)
        conversation = await session.get(Conversation, conversation_id)
        ruchy = (
            await session.scalars(select(kredyty.RuchKredytow).where(kredyty.RuchKredytow.run_id == run_id))
        ).all()
    assert run is not None and run.status == "failed" and run.error == odmowa
    assert not log.exists(), "CLI konta klienta nie może wystartować bez piaskownicy"
    # Odmowa przed sesją CLI i katalogiem zadania: po zadaniu nic nie zostaje.
    assert conversation is not None and conversation.claude_session_id is None
    assert not (settings.work_dir / f"cli-{run_id}").exists()
    koniec = [event for event in await events(database, run_id) if event.type == "run.failed"]
    assert koniec and koniec[-1].data["error"] == odmowa
    assert (await kredyty.stan(database, klient)).saldo == 10
    assert not ruchy


async def test_niedzialajacy_bwrap_wlasciciel_instalacji_pracuje_jak_dotad(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bwrap_nie_dziala: Path
) -> None:
    """Właściciel instalacji ma dostęp do serwera tak czy inaczej — jak w terminalu modułu Kod."""
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    settings = settings.model_copy(update={"agent_piaskownica": True})

    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done", run.error
    # CLI wystartował wprost — przez atrapę bwrap nie wystartowałby wcale.
    assert len(calls(log)) == 1


async def test_wylaczona_piaskownica_konto_klienta_odmawia_pracy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Wyłącznik ``agent_piaskownica`` służy diagnostyce właściciela instalacji, nie kontom klientów.

    Tak samo terminal modułu Kod: bez piaskownicy polecenie konta klienta dostaje odmowę.
    """
    from nexus.agent.runner import BrakPiaskownicy

    settings, database, conversation_id, run_id, _file_id, log = await prepare(tmp_path, monkeypatch, "text")
    assert settings.agent_piaskownica is False
    await konto_klienta(database, conversation_id)

    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.error == str(BrakPiaskownicy())
    assert not log.exists()


def test_serwer_mcp_dostaje_kod_z_tego_samego_miejsca_co_proces_roboczy() -> None:
    """Narzędzia i agent mają pochodzić z jednego kodu — także po wymianie wydania.

    Serwer MCP startuje w przestrzeni użytkownika, więc `python -m nexus.mcp_server`
    nie znajdzie tam pakietu przy bieżącym katalogu i sięgnąłby po instalację edytowalną
    z venv, czyli po stan roboczy repozytorium. `PYTHONPATH` przecina tę drogę.
    """
    from pathlib import Path

    import nexus as nexus_pakiet
    from nexus.agent.runner import mcp_config

    konfiguracja = mcp_config(uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    serwer = next(iter(konfiguracja["mcpServers"].values()))
    oczekiwany = str(Path(nexus_pakiet.__file__).resolve().parents[1])

    assert serwer["env"]["PYTHONPATH"].split(os.pathsep)[0] == oczekiwany


def test_diagnostyka_widzi_zadania_stojace_w_kolejce(tmp_path: Path) -> None:
    """Instalacja bez procesu roboczego przyjmuje zadania i nigdy ich nie wykonuje.

    Jedynym śladem jest zaległość w kolejce — dlatego `doctor` pyta o nią wprost.
    """
    from datetime import timedelta

    from nexus.db import Conversation, Run, utcnow
    from nexus.doctor import KOLEJKA_ALARM_MIN, check_kolejka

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
        wynik = await check_kolejka(ustawienia)
        return wynik.ok, wynik.detail

    # Zadanie świeżo w kolejce to normalna praca, nie usterka.
    asyncio.run(przygotuj(0))
    assert asyncio.run(sprawdz())[0] is True

    asyncio.run(przygotuj(KOLEJKA_ALARM_MIN + 10))
    ok, szczegoly = asyncio.run(sprawdz())
    assert ok is False
    assert "proces roboczy" in szczegoly


def test_diagnostyka_kolejki_przy_dlugich_pracach(tmp_path: Path) -> None:
    """Wznowiony przebieg i komplet zajętych miejsc to zwykła praca, nie martwy proces roboczy."""
    from nexus.doctor import KOLEJKA_ALARM_MIN, check_kolejka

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
        wynik = await check_kolejka(ustawienia)
        return wynik.ok, wynik.detail

    # Wznowiony po wydaniu: założony godziny temu, ale w kolejce dopiero od chwili.
    dawno = utcnow() - timedelta(hours=5)
    asyncio.run(dodaj(status="queued", created_at=dawno, heartbeat_at=utcnow(), wznowienia=1))
    assert asyncio.run(sprawdz())[0] is True

    # Zaległość przy komplecie zajętych miejsc: zadanie czeka na miejsce, nie na proces.
    asyncio.run(dodaj(status="running", heartbeat_at=utcnow()))
    asyncio.run(dodaj(status="queued", created_at=utcnow() - timedelta(minutes=KOLEJKA_ALARM_MIN + 10)))
    ok, szczegoly = asyncio.run(sprawdz())
    assert ok is True and "wolne miejsce" in szczegoly


def test_diagnostyka_nie_przewraca_sie_na_jednej_kontroli(monkeypatch: pytest.MonkeyPatch) -> None:
    """Po to uruchamia się diagnostykę, żeby zobaczyć wszystko, co nie działa.

    Kontrola mowy wywoływała `ffmpeg`; brak programu wychodził jako `FileNotFoundError`
    i przerywał `doctor` w połowie — reszty kontroli nikt już nie zobaczył.
    """
    from nexus import doctor

    def wybuch() -> doctor.Check:
        raise FileNotFoundError(2, "No such file or directory", "ffmpeg")

    monkeypatch.setattr(doctor, "check_font", wybuch)

    wyniki = doctor.run_checks(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    przerwane = [wynik for wynik in wyniki if wynik.name == "kontrola przerwana"]
    assert len(przerwane) == 1
    assert "ffmpeg" in przerwane[0].detail
    # Pozostałe kontrole i tak się wykonały.
    assert len(wyniki) > 5


def test_nieoczekiwany_blad_nie_pokazuje_wnetrza_serwera() -> None:
    """Na ekran idzie zdanie do przeczytania, treść wyjątku zostaje w dzienniku.

    Wyjątek bywa niesie ścieżkę na serwerze albo fragment zapytania do bazy — rzeczy,
    których użytkownik nie powinien widzieć, a które i tak nic mu nie mówią.
    """
    import inspect

    from nexus.agent import runner as modul_runnera
    from nexus.tworczy import zadania

    for zrodlo in (inspect.getsource(modul_runnera), inspect.getsource(zadania)):
        assert 'f"Błąd wewnętrzny: {error}"' not in zrodlo
        assert "Coś poszło nie tak po naszej stronie" in zrodlo


def test_polecenie_systemowe_zakazuje_rozmowy_o_rozliczeniach() -> None:
    """Liczba kredytów nie ma prawa wyjść do użytkownika — także ustami asystenta.

    Interfejs zasady pilnuje (moduł Płatności pokazuje pasek wykorzystania, nie liczby),
    ale polecenie systemowe uczyło dotąd modelu, że „podagenci kosztują użytkownika
    dodatkowe kredyty”. Żadne narzędzie nie podaje stanu konta, więc konkretnej liczby
    asystent nie wymyśli — ale samo pojęcie mogło trafić do odpowiedzi jako wymówka
    („zrobię prościej, żeby nie zużyć kredytów”). Zasada stoi teraz wprost.
    """
    from nexus.agent.prompt import AGENTS_SECTION, SYSTEM_PROMPT

    assert "Rozliczenia nie są tematem rozmowy." in SYSTEM_PROMPT
    assert "Nie podawaj stanu konta" in SYSTEM_PROMPT
    # Uzasadnienie doboru podagentów zostaje, ale bez odsyłania użytkownika do rachunku.
    assert "kredyty" not in AGENTS_SECTION
