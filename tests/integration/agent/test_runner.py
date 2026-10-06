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
import sys
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import nexus_agent
import pytest
from nexus_agent.account_services import AccountServices, ConfiguredPlanPolicy
from nexus_agent.config import Settings
from nexus_agent.db import (
    ADMIN_OWNER,
    Conversation,
    Message,
    Run,
    RunEvent,
    Setting,
    StoredFile,
    ToolCall,
    utcnow,
)
from nexus_agent.engine.cli_command import build_command
from nexus_agent.engine.cli_constants import ALLOWED_TOOLS, RATE_LIMIT_KEY
from nexus_agent.engine.run_files import tool_display_name
from nexus_agent.engine.runner import AgentRunner
from nexus_agent.engine.stream_parser import (
    friendly_error,
    parse_tool_result,
    strip_images,
)
from nexus_agent.execution.credit_cleanup import release_sessions_without_credits
from nexus_agent.tools import registry
from sqlalchemy import delete, select, update
from support.credit_ledger import InMemoryCreditLedger
from support.run_setup import add_run, calls, events, prepare

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="grupy procesów i skrypty wykonywalne POSIX"
)


def metered(settings: Settings, ledger: InMemoryCreditLedger) -> AccountServices:
    return AccountServices(credits=ledger, plans=ConfiguredPlanPolicy(settings))


async def test_cli_run_with_mcp_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings, database, conversation_id, run_id, file_id, log = await prepare(tmp_path, monkeypatch)
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
        messages = (
            await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
            )
        ).all()
        call = await session.scalar(select(ToolCall).where(ToolCall.run_id == run_id))
        results = (
            await session.scalars(select(StoredFile).where(StoredFile.origin == "result"))
        ).all()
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
    assert finished.data["name"] == "create_archive" and finished.data["files"][0]["id"] == str(
        results[0].id
    )

    (invocation,) = calls(log)
    args = invocation["args"]
    assert invocation["token"] == "token-testowy" and not invocation["api_key_present"]
    # Każde konto Nexusa ma własny katalog konfiguracji CLI i katalog sesji (G16).
    account = f"k{ADMIN_OWNER.hex}"
    assert invocation["config_dir"] == str(settings.claude_profile_dir / "konta" / account)
    assert invocation["project_dir_name"] == account
    assert args[args.index("--session-id") + 1] == conversation.claude_session_id
    assert "--resume" not in args and "--strict-mcp-config" in args
    assert f"file_id: {file_id}" in invocation["prompt"]


async def test_second_run_resumes_cli_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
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
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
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


async def test_cancel_kills_cli_process_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    before = set(asyncio.all_tasks())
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
    remaining = [
        pending_task for pending_task in asyncio.all_tasks() - before if not pending_task.done()
    ]
    assert remaining == [], f"bieg zostawił niedokończone zadania: {remaining}"


async def test_run_deleted_from_database_stops_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Usunięcie konta kasuje rozmowy i przebiegi wprost w bazie. Bez wiersza przebiegu
    # agent nie widział prośby o anulowanie i pracował (z procesami w tle) do limitu czasu.
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    before = set(asyncio.all_tasks())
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
    remaining = [
        pending_task for pending_task in asyncio.all_tasks() - before if not pending_task.done()
    ]
    assert remaining == [], f"bieg zostawił niedokończone zadania: {remaining}"


async def test_cancelled_run_pays_for_unfinished_turn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Zużycie znał dopiero wynik tury, więc anulowanie w jej trakcie kosztowało tylko opłatę
    # minimalną. Odpowiedź modelu przysłana przez CLI dwa razy liczy się raz.
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "usage"
    )
    ledger = InMemoryCreditLedger()
    ledger.grant(ADMIN_OWNER, 1_000)
    task = asyncio.create_task(
        AgentRunner(settings, database, services=metered(settings, ledger)).execute(run_id)
    )
    for _ in range(100):
        if log.exists():
            break
        await asyncio.sleep(0.1)
    await asyncio.sleep(1.5)
    async with database.session() as session:
        await session.execute(update(Run).where(Run.id == run_id).values(cancel_requested=True))
    await asyncio.wait_for(task, 30)
    # 80 tys. żetonów wejścia to 80 kredytów, 4 tys. wyjścia — 20.
    assert ledger.spent_by_run(run_id) == [-100]


async def test_run_stopped_when_credits_run_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "usage"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2})
    ledger = InMemoryCreditLedger()
    ledger.grant(ADMIN_OWNER, 50)
    await asyncio.wait_for(
        AgentRunner(settings, database, services=metered(settings, ledger)).execute(run_id), 30
    )
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.end_reason == "kredyty"
    assert "Skończyły się kredyty" in run.error and "24 h" in run.error
    # Koszt (100) przekroczył saldo (50): schodzi tyle, ile było — konto nie ma długu.
    assert await ledger.balance(ADMIN_OWNER) == 0


async def test_idle_agent_stopped_with_its_processes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "hang"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2, "run_idle_s": 1})
    ledger = InMemoryCreditLedger()
    ledger.grant(ADMIN_OWNER, 1_000)
    await asyncio.wait_for(
        AgentRunner(settings, database, services=metered(settings, ledger)).execute(run_id), 30
    )
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed" and run.end_reason == "bezczynnosc"
    assert "Agent nie pracował od 1 min" in run.error


async def test_idle_after_result_ends_background_work_without_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Odpowiedź gotowa, w tle został tylko np. serwer podglądu: to koniec pracy, nie awaria.
    settings, database, _conversation_id, run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "background"
    )
    settings = settings.model_copy(update={"run_check_s": 0.2, "run_idle_s": 1})
    ledger = InMemoryCreditLedger()
    ledger.grant(ADMIN_OWNER, 1_000)
    await asyncio.wait_for(
        AgentRunner(settings, database, services=metered(settings, ledger)).execute(run_id), 30
    )
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done" and run.end_reason == "bezczynnosc"
    assert run.error == ""


async def test_work_state_deleted_after_a_day_without_top_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, _run_id, _file_id, _log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    teraz = utcnow()

    async def stopped(owner: uuid.UUID, cli_session_id: str, hours_ago: int) -> uuid.UUID:
        conversation = Conversation(
            id=uuid.uuid4(), owner_id=owner, claude_session_id=cli_session_id
        )
        run = Run(
            id=uuid.uuid4(),
            conversation_id=conversation.id,
            status="failed",
            end_reason="kredyty",
            created_at=teraz - timedelta(hours=hours_ago + 1),
            finished_at=teraz - timedelta(hours=hours_ago),
        )
        async with database.session() as session:
            session.add(conversation)
            await session.flush()
            session.add(run)
        directory = settings.claude_profile_dir / "projects" / "p"
        (directory / cli_session_id / "subagents").mkdir(parents=True)
        (directory / f"{cli_session_id}.jsonl").write_text("{}\n", encoding="utf-8")
        return run.id

    without_credit = await stopped(uuid.uuid4(), "s-bez", 25)
    topped_up = await stopped(ADMIN_OWNER, "s-dol", 25)
    fresh = await stopped(uuid.uuid4(), "s-swieza", 2)
    continued = await stopped(uuid.uuid4(), "s-dalej", 25)
    ledger = InMemoryCreditLedger()
    ledger.grant(ADMIN_OWNER, 100)
    async with database.session() as session:
        # Nowa wiadomość po zatrzymaniu: użytkownik doładował konto i pracuje dalej.
        conversation_continues = await session.scalar(
            select(Run.conversation_id).where(Run.id == continued)
        )
        session.add(Run(conversation_id=conversation_continues, status="done", created_at=teraz))

    assert await release_sessions_without_credits(settings, database, ledger) == 1
    directory = settings.claude_profile_dir / "projects" / "p"
    assert not (directory / "s-bez.jsonl").exists() and not (directory / "s-bez").exists()
    assert all(
        (directory / f"{cli_session_id}.jsonl").exists()
        for cli_session_id in ("s-dol", "s-swieza", "s-dalej")
    )
    async with database.session() as session:
        reasons = {
            run: (await session.get(Run, run)).end_reason  # type: ignore[union-attr]
            for run in (without_credit, topped_up, fresh, continued)
        }
    assert reasons == {
        without_credit: "kredyty_sesja_usunieta",
        topped_up: "kredyty_doladowane",
        fresh: "kredyty",
        continued: "kredyty_doladowane",
    }


def test_command_uses_whitelist_and_resume(tmp_path: Path) -> None:
    settings = Settings(
        claude_model="claude-opus-5", claude_fallback_model="claude-sonnet-5", claude_effort="high"
    )
    command = build_command(settings, tmp_path / "mcp.json", "abc", resume=True)
    assert (
        command[command.index("--allowed-tools") + 1 : command.index("--allowed-tools") + 3]
        == ALLOWED_TOOLS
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
    assert parse_tool_result({"is_error": True, "content": "Błąd: brak pliku"}) == (
        "brak pliku",
        [],
    )
    assert strip_images(block["content"])[1] == {"type": "text", "text": "[podgląd obrazu]"}
    assert tool_display_name("mcp__nexus__ocr_documents") == "ocr_documents"
    overload = friendly_error("Claude AI usage limit reached|1760000000")
    assert "przeciążona" in overload and "claude" not in overload.lower()


@pytest.mark.parametrize("name", registry.names())
def test_tool_names_are_valid_for_mcp(name: str) -> None:
    assert re.fullmatch(r"[a-z][a-z0-9_]{1,63}", name)


# --- podagenci, tryby rozmów, wiele sesji ----------------------------------------------------


def _assert_nested_events(evts: list[Any], results: list[Any]) -> None:
    """Zdarzenia podagentów: zagnieżdżenie, postęp, pliki i brak stanu limitów kont silnika."""
    started = [e.data for e in evts if e.type == "tool.started"]
    assert started[0]["agent"] == {
        "description": "Konwersja skanu",
        "subagent_type": "pomocnik",
        "background": False,
    }
    assert started[1]["agent"]["background"] is True
    assert (
        next(d for d in started if d["tool_use_id"] == "toolu_s1")["parent_tool_use_id"]
        == "toolu_a1"
    )
    nested_text = [
        e.data for e in evts if e.type == "text.delta" and e.data.get("parent_tool_use_id")
    ]
    assert {d["parent_tool_use_id"] for d in nested_text} == {"toolu_a1", "toolu_a2"}
    progress = [
        e.data
        for e in evts
        if e.type == "tool.progress" and e.data.get("tool_use_id") == "toolu_a2"
    ]
    assert [d["text"] for d in progress] == ["Pracuje w tle…", "Czytam dokument"]
    finished = {e.data["tool_use_id"]: e.data for e in evts if e.type == "tool.finished"}
    assert finished["toolu_s1"]["parent_tool_use_id"] == "toolu_a1"
    assert finished["toolu_a1"]["files"][0]["id"] == str(results[0].id)
    # Stan limitów kont silnika nie może dotrzeć do użytkownika żadnym zdarzeniem.
    notices = [e.data["text"] for e in evts if e.type == "notice"]
    assert not any("limitu" in text or "Claude" in text for text in notices)
    assert "ToolSearch" not in {d["name"] for d in started}


def _assert_subagent_invocation(log: Path) -> None:
    """Argumenty CLI: podagenci dostają ograniczony zestaw narzędzi i przekazują tekst."""
    (invocation,) = calls(log)
    args = invocation["args"]
    agents = json.loads(invocation["files"]["--agents"])
    assert "Agent" not in agents["pomocnik"]["tools"]
    assert "mcp__nexus__create_archive" in agents["pomocnik"]["tools"]
    assert "--forward-subagent-text" in args
    assert args[args.index("--tools") + 1] == "ToolSearch,Agent,Workflow,WebSearch,WebFetch"


async def test_subagents_become_nested_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "agents"
    )
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
        tool_calls = {
            call.tool_use_id: call
            for call in (
                await session.scalars(select(ToolCall).where(ToolCall.run_id == run_id))
            ).all()
        }
        results = (
            await session.scalars(select(StoredFile).where(StoredFile.origin == "result"))
        ).all()
        messages = (
            await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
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
    assert (
        len(results) == 1
        and first.output_file_ids == [str(results[0].id)] == nested.output_file_ids
    )
    assert limits is not None and json.loads(limits.value)["status"] == "allowed"

    stored = [
        block for message in messages if message.kind == "assistant" for block in message.content
    ]
    assert [block["name"] for block in stored if block["type"] == "tool_use"] == [
        "podagent",
        "podagent",
    ]
    # Tekst podagentów nie trafia do historii rozmowy głównej.
    texts = " ".join(block.get("text", "") for block in stored)
    assert "Zamieniam skan" not in texts and "Gotowe – plik PNG" in texts

    _assert_nested_events(await events(database, run_id), results)
    _assert_subagent_invocation(log)


async def test_code_mode_runs_in_project_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    project = settings.code_dir / "sklep"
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
    assert invocation["git_author"] == settings.code_git_name
    assert args[args.index("--permission-mode") + 1] == "acceptEdits"
    assert "--add-dir" not in args
    assert "sesja programistyczna" in invocation["files"]["--append-system-prompt-file"]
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
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "text"
    )
    (settings.code_dir / "sklep").mkdir(parents=True)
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


def test_mcp_server_gets_code_from_same_place_as_worker() -> None:
    """Narzędzia i agent mają pochodzić z jednego kodu — także po wymianie wydania.

    Serwer MCP startuje w przestrzeni użytkownika, więc `python -m nexus.mcp_server`
    nie znajdzie tam pakietu przy bieżącym katalogu i sięgnąłby po instalację edytowalną
    z venv, czyli po stan roboczy repozytorium. `PYTHONPATH` przecina tę drogę.
    """
    from pathlib import Path

    from nexus_agent.engine.run_files import mcp_config

    config = mcp_config(uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    server = next(iter(config["mcpServers"].values()))
    expected = str(Path(nexus_agent.__file__).resolve().parents[1])

    assert server["env"]["PYTHONPATH"].split(os.pathsep)[0] == expected


def test_unexpected_error_does_not_expose_server_internals() -> None:
    """Na ekran idzie zdanie do przeczytania, treść wyjątku zostaje w dzienniku.

    Wyjątek bywa niesie ścieżkę na serwerze albo fragment zapytania do bazy — rzeczy,
    których użytkownik nie powinien widzieć, a które i tak nic mu nie mówią.
    """
    import inspect

    from nexus_agent.creative import tasks
    from nexus_agent.engine import runner as runner_modul

    for source in (inspect.getsource(runner_modul), inspect.getsource(tasks)):
        assert 'f"Błąd wewnętrzny: {error}"' not in source
        assert "Coś poszło nie tak po naszej stronie" in source


def test_system_command_forbids_talking_about_billing() -> None:
    """Liczba kredytów nie ma prawa wyjść do użytkownika — także ustami asystenta.

    Interfejs zasady pilnuje (moduł Płatności pokazuje pasek wykorzystania, nie liczby),
    ale polecenie systemowe uczyło dotąd modelu, że „podagenci kosztują użytkownika
    dodatkowe kredyty”. Żadne narzędzie nie podaje stanu konta, więc konkretnej liczby
    asystent nie wymyśli — ale samo pojęcie mogło trafić do odpowiedzi jako wymówka
    („zrobię prościej, żeby nie zużyć kredytów”). Zasada stoi teraz wprost.
    """
    from nexus_agent.engine.prompt import SYSTEM_PROMPT
    from nexus_agent.engine.prompt_sections import AGENTS_SECTION

    assert "Rozliczenia nie są tematem rozmowy." in SYSTEM_PROMPT
    assert "Nie podawaj stanu konta" in SYSTEM_PROMPT
    # Uzasadnienie doboru podagentów zostaje, ale bez odsyłania użytkownika do rachunku.
    assert "kredyty" not in AGENTS_SECTION
