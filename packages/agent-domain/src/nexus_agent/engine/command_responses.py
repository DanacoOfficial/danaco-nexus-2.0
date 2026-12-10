# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/command_responses.py
# Responsibility:   Implements command_responses.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Odpowiedzi Nexusa na polecenia „/” wykonywane lokalnie, bez udziału CLI."""

from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy import func, select

from nexus_agent.account_services import CreditAccounting
from nexus_agent.db import Conversation, Database, Message, Run, ToolCall, utcnow
from nexus_agent.engine.command_catalog import GROUP, NOT_IN_SERVICE
from nexus_agent.engine.commands import Decision, for_menu

# Sekcja obejmuje odpowiedzi liczone przez Nexusa.


def _thousand(count: float) -> str:
    # Przecinek dziesiętny tylko w liczbie; kropka skrótu „tys.” zostaje.
    return f"{count / 1000:.1f}".replace(".", ",") + " tys." if count >= 1000 else str(int(count))


async def local_response(
    database: Database,
    decision: Decision,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    mode: str,
    credits: CreditAccounting,
    current: uuid.UUID | None = None,
) -> str:
    """Funkcja zwraca odpowiedź Nexusa na polecenie zastąpione (Markdown po polsku).

    ``biezacy`` to przebieg, który odpowiada na polecenie — nie liczy się do zadań w toku.
    """
    pol = decision.command
    assert pol is not None
    if pol.name == "help":
        return help_(mode)
    if pol.name == "clear":
        return (
            "Ta rozmowa zostaje bez zmian. Żeby zacząć od czystej karty, otwórz nową rozmowę "
            "(przycisk „Nowa rozmowa”). Gdy chcesz tylko odciążyć kontekst i zostać w wątku, "
            "wpisz /compact."
        )
    if pol.name == "rename":
        return await _change_title(database, conversation_id, decision.arguments)
    if pol.name == "context":
        return await _context(database, conversation_id)
    if pol.name == "usage":
        return await _usage(database, conversation_id, credits)
    if pol.name == "status":
        return await _state(database, conversation_id, owner_id, current)
    if pol.name == "agents":
        return await _agents(database, conversation_id)
    if pol.name == "tasks":
        return await _tasks(database, conversation_id, owner_id, current)
    if pol.name == "insights":
        return await _account_summary(database, owner_id)
    return NOT_IN_SERVICE


def help_(mode: str) -> str:
    rows = ["Polecenia dostępne w rozmowie (wpisz „/”, żeby wybrać z listy):", ""]
    for group, group_name in GROUP.items():
        positions = [p for p in for_menu() if p["grupa"] == group]
        if not positions:
            continue
        rows.append(f"**{group_name}**")
        for p in positions:
            note = " _(sesja Kod)_" if p["tryby"] and mode not in p["tryby"] else ""
            arg = f" {p['argumenty']}" if p["argumenty"] else ""
            rows.append(f"- `/{p['nazwa']}{arg}` — {p['opis']}{note}")
        rows.append("")
    return "\n".join(rows).strip()


async def _change_title(database: Database, conversation_id: uuid.UUID, title: str) -> str:
    title = " ".join(title.split())[:200]
    if not title:
        return "Podaj nowy tytuł, np. /rename Oferta dla klienta."
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
        if conversation is None:
            return "Nie znalazłem tej rozmowy."
        if conversation.incognito:
            return "Rozmowa incognito nie ma tytułu."
        conversation.title = title
    return f"Tytuł rozmowy: „{title}”."


async def _last_tasks(database: Database, conversation_id: uuid.UUID, ile: int = 50) -> list[Run]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(Run)
                    .where(Run.conversation_id == conversation_id, Run.finished_at.is_not(None))
                    .order_by(Run.finished_at.desc())
                    .limit(ile)
                )
            ).all()
        )


async def _context(database: Database, conversation_id: uuid.UUID) -> str:
    for run in await _last_tasks(database, conversation_id, 20):
        context = int((run.usage or {}).get("kontekst_tokenow") or 0)
        if context:
            return (
                f"Kontekst rozmowy po ostatnim zadaniu: ok. **{_thousand(context)} tokenów** "
                "(instrukcja, narzędzia, historia i wyniki narzędzi). Gdy robi się ciasno, agent "
                "streszcza starszą część sam; możesz też wpisać /compact."
            )
    return "Ta rozmowa nie ma jeszcze zakończonego zadania z pomiarem kontekstu."


async def _usage(database: Database, conversation_id: uuid.UUID, credits: CreditAccounting) -> str:
    async with database.session() as session:
        runs = list(
            (await session.scalars(select(Run).where(Run.conversation_id == conversation_id))).all()
        )
        tools: dict[uuid.UUID, list[str]] = {}
        if runs:
            rows = await session.execute(
                select(ToolCall.run_id, ToolCall.name).where(
                    ToolCall.run_id.in_([run.id for run in runs])
                )
            )
            for run_id, name in rows.all():
                tools.setdefault(run_id, []).append(name)
    credits_ = sum(credits.run_cost(run.usage, tools.get(run.id, ())) for run in runs if run.usage)
    # Zadania, w których pracował agent — także nieudane; odpowiedzi Nexusa na polecenia mają puste
    # zużycie.
    runs = [run for run in runs if run.usage]
    sum_: dict[str, int] = {}
    for run in runs:
        for key in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        ):
            sum_[key] = sum_.get(key, 0) + int((run.usage or {}).get(key) or 0)
    input_ = (
        sum_.get("input_tokens", 0)
        + sum_.get("cache_read_input_tokens", 0)
        + sum_.get("cache_creation_input_tokens", 0)
    )
    from_cache = sum_.get("cache_read_input_tokens", 0)
    return "\n".join(
        [
            "Zużycie tej rozmowy:",
            "",
            f"- zadania: {len(runs)}",
            (
                f"- tokeny wejścia: {_thousand(input_)} (z pamięci podręcznej: "
                f"{_thousand(from_cache)})"
            ),
            f"- tokeny odpowiedzi: {_thousand(sum_.get('output_tokens', 0))}",
            f"- kredyty: {credits_}",
        ]
    )


async def _in_progress(
    database: Database, owner_id: uuid.UUID, current: uuid.UUID | None = None
) -> list[tuple[Run, Conversation]]:
    async with database.session() as session:
        return [
            (run, conversation)
            for run, conversation in (
                await session.execute(
                    select(Run, Conversation)
                    .join(Conversation, Conversation.id == Run.conversation_id)
                    .where(
                        Conversation.owner_id == owner_id,
                        Run.status.in_(("queued", "running")),
                        Run.id != (current or uuid.UUID(int=0)),
                    )
                    .order_by(Run.created_at)
                )
            ).all()
        ]


async def _subagents_in_progress(database: Database, conversation_id: uuid.UUID) -> list[ToolCall]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(ToolCall)
                    .join(Run, Run.id == ToolCall.run_id)
                    .where(
                        Run.conversation_id == conversation_id,
                        Run.status.in_(("queued", "running")),
                        ToolCall.name == "podagent",
                        ToolCall.status == "running",
                    )
                )
            ).all()
        )


def _title(conversation: Conversation) -> str:
    return "rozmowa incognito" if conversation.incognito else (conversation.title or "Nowa rozmowa")


async def _state(
    database: Database,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    current: uuid.UUID | None = None,
) -> str:
    from nexus_agent.engine.run_files import conversation_mode

    mode_names = {"chat": "rozmowa", "research": "Research", "code": "Kod", "site": "Strony"}
    async with database.session() as session:
        conversation = await session.get(Conversation, conversation_id)
        messages = await session.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation_id)
        )
    if conversation is None:
        return "Nie znalazłem tej rozmowy."
    meta = conversation.meta or {}
    mode = conversation_mode(meta)
    rows = [f"Rozmowa: **{_title(conversation)}**", "", f"- tryb: {mode_names.get(mode, mode)}"]
    if mode == "code" and meta.get("workspace"):
        rows.append(f"- projekt: {meta['workspace']}")
    rows.append(f"- wpisy w historii: {messages or 0}")
    trwajace = [
        run
        for run, _ in await _in_progress(database, owner_id, current)
        if run.conversation_id == conversation_id
    ]
    rows.append(f"- zadania w toku w tej rozmowie: {len(trwajace)}")
    last = await _last_tasks(database, conversation_id, 1)
    if last:
        names = {"done": "zakończone", "failed": "nieudane", "cancelled": "anulowane"}
        rows.append(f"- ostatnie zadanie: {names.get(last[0].status, last[0].status)}")
    return "\n".join(rows)


async def _agents(database: Database, conversation_id: uuid.UUID) -> str:
    rows = [
        ("**Podagenci w rozmowie** — agent sam zleca im niezależne części zadania (możesz o to \
poprosić, "
        "np. „rozdziel to na 5 podagentów”):"),
        ("- `pomocnik` — praca na plikach narzędziami Nexusa, analiza, wyszukiwanie w sieci; w \
sesji Kod "
        "także zmiany w kodzie."),
        "",
    ]
    teraz = await _subagents_in_progress(database, conversation_id)
    if teraz:
        rows.append(f"**Pracują teraz w tej rozmowie:** {len(teraz)}")
        rows += [
            f"- {str((call.input or {}).get('description') or 'podagent')[:120]}" for call in teraz
        ]
    else:
        rows.append("Teraz w tej rozmowie nie pracuje żaden podagent.")
    return "\n".join(rows)


async def _tasks(
    database: Database,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    current: uuid.UUID | None = None,
) -> str:
    trwajace = await _in_progress(database, owner_id, current)
    rows = [
        "**Zadania w toku na Twoim koncie:**"
        if trwajace
        else "Na Twoim koncie nie trwa żadne zadanie."
    ]
    teraz = utcnow()
    for run, conversation in trwajace:
        od = run.started_at or run.created_at
        minutes = int((teraz - od).total_seconds() // 60) if od else 0
        state = "czeka w kolejce" if run.status == "queued" else f"pracuje od {minutes} min"
        here = " (ta rozmowa)" if conversation.id == conversation_id else ""
        rows.append(f"- {_title(conversation)}{here} — {state}")
    subagents = await _subagents_in_progress(database, conversation_id)
    if subagents:
        rows += ["", f"**Podagenci w tej rozmowie:** {len(subagents)} w pracy."]
    return "\n".join(rows)


async def _account_summary(database: Database, owner_id: uuid.UUID) -> str:
    od = utcnow() - timedelta(days=30)
    async with database.session() as session:
        conversations = await session.scalar(
            select(func.count(func.distinct(Run.conversation_id)))
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        tasks = await session.scalar(
            select(func.count())
            .select_from(Run)
            .join(Conversation, Conversation.id == Run.conversation_id)
            .where(Conversation.owner_id == owner_id, Run.created_at >= od)
        )
        tools = (
            await session.execute(
                select(ToolCall.name, func.count())
                .join(Run, Run.id == ToolCall.run_id)
                .join(Conversation, Conversation.id == Run.conversation_id)
                .where(Conversation.owner_id == owner_id, Run.created_at >= od)
                .group_by(ToolCall.name)
                .order_by(func.count().desc())
                .limit(8)
            )
        ).all()
    rows = [
        "Twoja praca z agentem w ostatnich 30 dniach:",
        "",
        f"- rozmowy z zadaniami: {conversations or 0}",
        f"- zadania: {tasks or 0}",
    ]
    if tools:
        rows.append("- najczęściej używane narzędzia: " + ", ".join(f"{n} ({c})" for n, c in tools))
    return "\n".join(rows)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
