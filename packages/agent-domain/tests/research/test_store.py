# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/research/test_store.py
# Responsibility:   Implements test_store.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Baza wiedzy: kolekcje kont, źródła bez powtórzeń, notatki, indeksowanie i tekst plików."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pymupdf
import pytest

from nexus_agent.config import Settings
from nexus_agent.db import Database
from nexus_agent.db.research_models import KnowledgeNote, KnowledgeSource
from nexus_agent.research import store


class FakeIndex:
    """Klasa zapisuje wywołania indeksu wektorowego i pozwala zasymulować awarię."""

    def __init__(self, chunks: int = 2, failure: Exception | None = None) -> None:
        self.chunks = chunks
        self.failure = failure
        self.indexed: list[tuple[uuid.UUID, str, str, uuid.UUID | None]] = []
        self.deleted: list[uuid.UUID] = []

    def index(
        self,
        file_id: uuid.UUID,
        name: str,
        conversation_id: uuid.UUID | None,
        pages: list[tuple[int | None, str]],
        owner_id: uuid.UUID | None = None,
    ) -> int:
        if self.failure is not None:
            raise self.failure
        self.indexed.append((file_id, name, pages[0][1], owner_id))
        return self.chunks

    def delete(self, file_id: uuid.UUID) -> None:
        if self.failure is not None:
            raise self.failure
        self.deleted.append(file_id)

    def search(
        self, query: str, limit: int = 8, file_ids: list[str] | None = None
    ) -> list[dict[str, Any]]:
        return []


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'knowledge.db').as_posix()}")
    await db.create_schema()
    yield db
    await db.engine.dispose()


def test_excerpt_strips_markdown_and_shortens() -> None:
    assert (
        store.excerpt("# Tytuł\n- **punkt** `kod`\n1. pierwszy")
        == "Tytuł punkt kod pierwszy"
    )
    long = store.excerpt("słowo " * 200, limit=20)
    assert long.endswith("…") and len(long) <= 20


async def test_collections_are_separate_per_account(database: Database) -> None:
    anna, piotr = uuid.uuid4(), uuid.uuid4()
    general = await store.resolve_collection(database, None, owner=anna)
    assert general is not None and general.name == store.DEFAULT_COLLECTION
    again = await store.resolve_collection(database, "  ogólne ", owner=anna)
    assert again is not None and again.id == general.id
    other = await store.resolve_collection(database, "Ogólne", owner=piotr)
    assert other is not None and other.id != general.id
    assert (
        await store.resolve_collection(database, general.id, owner=piotr, create=False)
        is None
    )
    by_id = await store.resolve_collection(database, str(general.id), owner=anna)
    assert by_id is not None and by_id.id == general.id
    assert (
        await store.resolve_collection(database, "Brak", owner=anna, create=False)
        is None
    )
    unknown = await store.resolve_collection(database, uuid.uuid4(), owner=anna)
    assert unknown is not None and unknown.name == store.DEFAULT_COLLECTION
    assert store._uuid("nie-uuid") is None


async def test_save_source_updates_same_url_and_counts(database: Database) -> None:
    collection = await store.resolve_collection(database, "Badania", owner=uuid.uuid4())
    assert collection is not None
    first, created = await store.save_source(
        database,
        collection,
        kind="strona",
        title="  Pierwsza   wersja ",
        content="treść",
        url="https://a.pl",
        meta={"description": "opis"},
    )
    second, created_again = await store.save_source(
        database,
        collection,
        kind="praca",
        title="Druga",
        content="nowa treść",
        url="https://a.pl",
        meta={"authors": ["A"]},
    )
    assert created is True and created_again is False and second.id == first.id
    assert (
        second.meta == {"description": "opis", "authors": ["A"]}
        and second.kind == "praca"
    )
    loose, _created = await store.save_source(
        database, collection, kind="dziwny", title="", content="x" * 10
    )
    assert loose.kind == "tekst" and loose.title == "Bez tytułu"
    file_id = uuid.uuid4()
    await store.save_source(
        database,
        collection,
        kind="plik",
        title="plik.pdf",
        content="a",
        file_id=file_id,
    )
    _same, created_file = await store.save_source(
        database,
        collection,
        kind="plik",
        title="plik.pdf",
        content="b",
        file_id=file_id,
    )
    assert created_file is False
    note = await store.save_note(
        database, collection, title="", content="**Wniosek** z badania"
    )
    assert note.title == "Wniosek z badania"
    counts = await store.collection_counts(database)
    assert counts[collection.id] == (3, 1)

    payload = store.source_payload(second, full=True)
    assert (
        payload["content"] == "nowa treść"
        and payload["chars"] == 10
        and payload["excerpt"] == "opis"
    )
    assert "content" not in store.source_payload(second)
    assert store.note_payload(note)["source_id"] is None
    assert store.collection_payload(collection, 3, 1)["sources"] == 3


async def test_index_entry_marks_success_and_failure(database: Database) -> None:
    owner = uuid.uuid4()
    collection = await store.resolve_collection(database, "Indeks", owner=owner)
    assert collection is not None
    source, _created = await store.save_source(
        database,
        collection,
        kind="praca",
        title="Praca",
        content="treść pracy",
        meta={"authors": ["Jan Nowak"], "description": "abstrakt"},
    )
    index = FakeIndex()
    assert await store.index_entry(database, index, KnowledgeSource, source.id) == ""
    _id, name, text, indexed_owner = index.indexed[0]
    assert name == "Praca" and indexed_owner == owner
    assert text == "Praca\nJan Nowak\nabstrakt\n\ntreść pracy"

    empty = FakeIndex(chunks=0)
    assert (
        await store.index_entry(database, empty, KnowledgeSource, source.id)
        == "Brak tekstu do zaindeksowania."
    )
    broken = FakeIndex(failure=RuntimeError("Qdrant nie odpowiada"))
    error = await store.index_entry(database, broken, KnowledgeSource, source.id)
    assert "Qdrant nie odpowiada" in error
    async with database.session() as session:
        fresh = await session.get(KnowledgeSource, source.id)
    assert (
        fresh is not None and fresh.indexed is False and "Qdrant" in fresh.index_error
    )

    note = await store.save_note(database, collection, title="N", content="notatka")
    assert await store.index_entry(database, index, KnowledgeNote, note.id) == ""
    assert (
        await store.index_entry(database, index, KnowledgeNote, uuid.uuid4())
        == "Nie znaleziono wpisu."
    )


async def test_forget_entries_tolerates_index_failures() -> None:
    index = FakeIndex()
    ids = [uuid.uuid4(), uuid.uuid4()]
    await store.forget_entries(index, ids)
    assert index.deleted == ids
    await store.forget_entries(FakeIndex(failure=RuntimeError("awaria")), ids)
    await store.forget_entries(index, [])


def test_extract_file_text_by_type(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    pdf = tmp_path / "a.pdf"
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Tekst PDF")
    document.save(pdf)
    document.close()
    assert "Tekst PDF" in store.extract_file_text(
        settings, pdf, "a.pdf", "application/octet-stream"
    )
    html = tmp_path / "a.html"
    html.write_text("<p>Akapit HTML</p>", encoding="utf-8")
    assert store.extract_file_text(settings, html, "a.html", "") == "Akapit HTML"
    notes = tmp_path / "a.md"
    notes.write_text("# Notatki", encoding="utf-8")
    assert store.extract_file_text(settings, notes, "a.md", "") == "# Notatki"
    with pytest.raises(ValueError, match="OCR"):
        store.extract_file_text(settings, notes, "zdjecie.jpg", "image/jpeg")

    seen: list[str] = []

    def tika(_context: Any, reference: Any) -> str:
        seen.append(reference.name)
        return "  Tekst   z  Tika "

    monkeypatch.setattr("nexus_agent.tools.files._tika_text", tika)
    docx = tmp_path / "a.docx"
    docx.write_bytes(b"PK")
    assert (
        store.extract_file_text(
            settings, docx, "a.docx", "application/vnd.openxmlformats"
        )
        == "Tekst z Tika"
    )
    assert seen == ["a.docx"]


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
