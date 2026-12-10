# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/tools/test_knowledge_tools.py
# Responsibility:   Implements test_knowledge_tools.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzia bazy wiedzy agenta: zapis źródeł i notatek, odczyt kolekcji i rozdział kont."""

from __future__ import annotations

import asyncio
import threading
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.tools import knowledge_tools
from nexus_agent.tools.base import ToolContext, ToolError
from nexus_agent.tools.knowledge_tools import (
    KnowledgeNotesInput,
    KnowledgeReadInput,
    KnowledgeSaveInput,
    _like_pattern,
    knowledge_notes,
    knowledge_read,
    knowledge_save,
)


class FakeIndex:
    """Klasa zapisuje indeksowane wpisy; ``failing`` symuluje niedostępną bazę wektorową."""

    def __init__(self) -> None:
        self.failing = False
        self.indexed: list[str] = []

    def index(
        self,
        file_id: uuid.UUID,
        name: str,
        _conversation: Any,
        _pages: Any,
        owner_id: Any = None,
    ) -> int:
        if self.failing:
            raise RuntimeError("Qdrant nie odpowiada")
        self.indexed.append(name)
        return 1

    def delete(self, _file_id: uuid.UUID) -> None:
        return None


@pytest.fixture
def environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    url = f"sqlite+aiosqlite:///{(tmp_path / 'knowledge.db').as_posix()}"

    async def prepare() -> None:
        database = Database(url)
        await database.create_schema()
        await database.engine.dispose()

    asyncio.run(prepare())
    settings = Settings(data_dir=tmp_path / "data", database_url=url)
    index = FakeIndex()
    monkeypatch.setattr(knowledge_tools, "knowledge_base", lambda _ctx: index)
    pages = {
        "https://example.org/a": SimpleNamespace(
            title="Strona A",
            text="Treść strony A " * 10,
            description="Opis A",
            site_name="",
            author="",
            published="",
            language="pl",
            final_url="https://example.org/a/",
            truncated=False,
        )
    }
    monkeypatch.setattr(knowledge_tools, "fetch_source", lambda _ctx, url: pages[url])
    monkeypatch.setenv("DANACO_NEXUS_2_CONVERSATION_ID", "rozmowa-1")
    return SimpleNamespace(settings=settings, index=index)


def _ctx(environment: SimpleNamespace, owner: uuid.UUID) -> ToolContext:
    return ToolContext(
        environment.settings,
        uuid.uuid4(),
        resolve_file=lambda _id: None,  # type: ignore[arg-type,return-value]
        cancel=threading.Event(),
        progress=lambda _text: None,
        owner_id=owner,
    )


def test_save_fetches_page_updates_same_url_and_adds_note(
    environment: SimpleNamespace,
) -> None:
    ctx = _ctx(environment, uuid.uuid4())
    first = knowledge_save(
        ctx,
        KnowledgeSaveInput(
            url="https://example.org/a", collection="Badania", note="Ważny wniosek"
        ),
    )
    assert first.data["created"] is True and first.data["collection"] == "Badania"
    assert (
        first.data["title"] == "Strona A"
        and first.data["indexed"] is True
        and "note_id" in first.data
    )
    assert first.summary.startswith("Zapisano w bazie wiedzy: Strona A")
    again = knowledge_save(
        ctx, KnowledgeSaveInput(url="https://example.org/a", collection="badania")
    )
    assert (
        again.data["created"] is False
        and again.data["source_id"] == first.data["source_id"]
    )
    assert again.summary.startswith("Zaktualizowano")

    read = knowledge_read(
        ctx,
        KnowledgeReadInput(source_id=first.data["source_id"], max_chars=500, offset=10),
    )
    assert (
        read.data["meta"]["description"] == "Opis A"
        and read.data["meta"]["final_url"] == "https://example.org/a/"
    )
    assert (
        read.data["meta"]["conversation_id"] == "rozmowa-1"
        and read.data["offset"] == 10
    )
    assert read.data["next_offset"] is None


def test_save_text_with_citation_and_index_failure(
    environment: SimpleNamespace,
) -> None:
    ctx = _ctx(environment, uuid.uuid4())
    environment.index.failing = True
    saved = knowledge_save(
        ctx,
        KnowledgeSaveInput(
            title="Praca",
            content="Treść pracy " * 5000,
            kind="praca",
            authors=["Jan Nowak"],
            doi="https://doi.org/10.1/ABC",
            year=2024,
            citation="Nowak (2024)",
        ),
    )
    assert saved.data["indexed"] is False and "Qdrant" in saved.data["index_error"]
    assert saved.data["collection"] == "Ogólne"
    part = knowledge_read(
        ctx, KnowledgeReadInput(source_id=saved.data["source_id"], max_chars=500)
    )
    assert len(part.data["content"]) == 500 and part.data["next_offset"] == 500
    assert part.data["meta"]["doi"] == "10.1/abc" and part.data["meta"]["year"] == 2024
    with pytest.raises(ToolError, match="url"):
        knowledge_save(ctx, KnowledgeSaveInput())


def test_notes_add_list_filter_and_escape_wildcards(
    environment: SimpleNamespace,
) -> None:
    ctx = _ctx(environment, uuid.uuid4())
    source = knowledge_save(
        ctx,
        KnowledgeSaveInput(title="Źródło", content="tekst źródła", collection="Ceny"),
    )
    added = knowledge_notes(
        ctx,
        KnowledgeNotesInput(
            action="add",
            collection="Ceny",
            title="Rabat",
            content="Rabat 50% dla stałych klientów",
            source_id=source.data["source_id"],
        ),
    )
    assert (
        added.data["collection"] == "Ceny"
        and added.summary == "Zapisano notatkę: Rabat"
    )
    knowledge_notes(
        ctx,
        KnowledgeNotesInput(
            action="add", collection="Ceny", content="Marża 30 procent"
        ),
    )
    everything = knowledge_notes(ctx, KnowledgeNotesInput(collection="Ceny"))
    assert (
        len(everything.data["notes"]) == 2 and everything.data["collection"] == "Ceny"
    )
    percent = knowledge_notes(ctx, KnowledgeNotesInput(query="50%"))
    assert [note["title"] for note in percent.data["notes"]] == ["Rabat"]
    assert knowledge_notes(ctx, KnowledgeNotesInput(query="_")).data["notes"] == []
    assert _like_pattern(" a_b\\c ") == "%a\\_b\\\\c%"
    with pytest.raises(ToolError, match="pusta"):
        knowledge_notes(ctx, KnowledgeNotesInput(action="add", content="  "))
    with pytest.raises(ToolError, match="kolekcji"):
        knowledge_notes(ctx, KnowledgeNotesInput(collection="Brak"))


def test_read_collections_and_account_isolation(environment: SimpleNamespace) -> None:
    anna, piotr = _ctx(environment, uuid.uuid4()), _ctx(environment, uuid.uuid4())
    source = knowledge_save(
        anna,
        KnowledgeSaveInput(title="Umowa", content="treść umowy", collection="Prawo"),
    )
    note = knowledge_notes(
        anna,
        KnowledgeNotesInput(action="add", collection="Prawo", content="Termin 14 dni"),
    )
    collection = knowledge_read(anna, KnowledgeReadInput(collection="Prawo"))
    assert collection.data["sources"] == 1 and collection.data["notes"] == 1
    assert collection.data["note_list"][0]["excerpt"] == "Termin 14 dni"
    listing = knowledge_read(anna, KnowledgeReadInput())
    assert [item["name"] for item in listing.data["collections"]] == ["Prawo"]
    assert (
        knowledge_read(anna, KnowledgeReadInput(note_id=note.data["note_id"])).data[
            "content"
        ]
        == "Termin 14 dni"
    )

    assert knowledge_read(piotr, KnowledgeReadInput()).data["collections"] == []
    for args in (
        KnowledgeReadInput(source_id=source.data["source_id"]),
        KnowledgeReadInput(note_id=note.data["note_id"]),
        KnowledgeReadInput(collection="Prawo"),
    ):
        with pytest.raises(ToolError, match="Nie znaleziono"):
            knowledge_read(piotr, args)
    with pytest.raises(ToolError, match="źródła"):
        knowledge_notes(
            piotr,
            KnowledgeNotesInput(
                action="add", content="x", source_id=source.data["source_id"]
            ),
        )
    assert knowledge_notes(piotr, KnowledgeNotesInput()).data["notes"] == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
