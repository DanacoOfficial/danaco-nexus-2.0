# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/knowledge_tools.py
# Responsibility:   Implements knowledge_tools.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzia bazy wiedzy: zapis źródeł, notatki i odczyt kolekcji."""

from __future__ import annotations

import os
from typing import Any, Literal

from pydantic import Field
from sqlalchemy import or_, select

from nexus_agent.db import Database
from nexus_agent.db.research_models import (
    KnowledgeCollection,
    KnowledgeNote,
    KnowledgeSource,
)
from nexus_agent.research import scholar_models, store
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)
from nexus_agent.tools.documents_index import knowledge_base

# --- Baza wiedzy ------------------------------------------------------------------------------
from nexus_agent.tools.research_support import (
    account_entry,
    fetch_source,
    with_database,
)


class KnowledgeSaveInput(ToolInput):
    url: str = Field(
        "", max_length=2000, description="Adres źródła; bez treści strona zostanie pobrana."
    )
    title: str = Field("", max_length=500, description="Tytuł (domyślnie z pobranej strony).")
    content: str = Field(
        "", max_length=500_000, description="Treść do zapisania (gdy nie pobierać strony)."
    )
    kind: Literal["strona", "praca", "tekst"] = Field("strona", description="Rodzaj źródła.")
    collection: str = Field(
        "", max_length=120, description="Id albo nazwa kolekcji (brak = „Ogólne”)."
    )
    authors: list[str] = Field(
        default_factory=list, max_length=50, description="Autorzy (dla prac)."
    )
    doi: str = Field("", max_length=200, description="DOI pracy.")
    year: int | None = Field(None, description="Rok publikacji.")
    citation: str = Field("", max_length=2000, description="Cytowanie (np. APA).")
    note: str = Field("", max_length=20000, description="Opcjonalna notatka dołączona do źródła.")


def _page_meta(page: Any, url: str) -> dict[str, Any]:
    """Metadane pobranej strony; puste wartości są pomijane."""
    fields = {
        "description": page.description,
        "site_name": page.site_name,
        "author": page.author,
        "published": page.published,
        "language": page.language,
        "final_url": page.final_url if page.final_url != url else "",
        "truncated": page.truncated,
    }
    return {key: value for key, value in fields.items() if value}


def _citation_meta(args: KnowledgeSaveInput) -> dict[str, Any]:
    fields = {
        "authors": args.authors,
        "doi": scholar_models.normalize_doi(args.doi),
        "year": args.year,
        "citation": args.citation,
        "saved_by": "agent",
        "conversation_id": os.environ.get("DANACO_NEXUS_2_CONVERSATION_ID", ""),
    }
    return {key: value for key, value in fields.items() if value}


@registry.register(
    "knowledge_save",
    """Odkłada stronę, pracę naukową albo własny tekst do bazy wiedzy, w wybranej kolekcji.
Kolekcję wskazujesz identyfikatorem albo nazwą; nieistniejąca kolekcja o podanej nazwie zostanie
utworzona. Podaj url, aby pobrać i zapisać stronę, albo content z gotową treścią. Treść jest
indeksowana, więc później można ją przeszukiwać (search_documents) i czytać (knowledge_read).
Ten sam adres w kolekcji jest aktualizowany, nie duplikowany.""",
    KnowledgeSaveInput,
)
def knowledge_save(ctx: ToolContext, args: KnowledgeSaveInput) -> ToolResult:
    if not args.url and not args.content:
        raise ToolError("Podaj adres (url) albo treść (content).")
    meta: dict[str, Any] = {}
    title, content = args.title, args.content
    if args.url and not args.content:
        ctx.progress(f"Pobieranie: {args.url[:120]}")
        page = fetch_source(ctx, args.url)
        title = title or page.title
        content = page.text
        meta.update(_page_meta(page, args.url))
    meta.update(_citation_meta(args))
    knowledge = knowledge_base(ctx)

    async def action(database: Database) -> dict[str, Any]:
        collection = await store.resolve_collection(
            database, args.collection or None, owner=ctx.owner_id
        )
        assert collection is not None
        record, created = await store.save_source(
            database,
            collection,
            kind=args.kind,
            title=title,
            content=content,
            url=args.url,
            meta=meta,
        )
        error = await store.index_entry(database, knowledge, KnowledgeSource, record.id)
        result = {
            "source_id": str(record.id),
            "collection_id": str(collection.id),
            "collection": collection.name,
            "title": record.title,
            "chars": len(record.content),
            "created": created,
            "indexed": not error,
        }
        if error:
            result["index_error"] = error
        if args.note:
            note = await store.save_note(
                database,
                collection,
                title=f"Notatka: {record.title}",
                content=args.note,
                source_id=record.id,
            )
            await store.index_entry(database, knowledge, KnowledgeNote, note.id)
            result["note_id"] = str(note.id)
        return result

    ctx.progress("Zapis w bazie wiedzy")
    result = with_database(ctx, action)
    verb = "Zapisano" if result["created"] else "Zaktualizowano"
    return ToolResult(
        result, f"{verb} w bazie wiedzy: {result['title'][:80]} ({result['collection']})"
    )


class KnowledgeNotesInput(ToolInput):
    action: Literal["add", "list"] = Field(
        "list", description="add – nowa notatka, list – przegląd notatek."
    )
    collection: str = Field("", max_length=120, description="Id albo nazwa kolekcji.")
    title: str = Field("", max_length=300, description="Tytuł notatki (add).")
    content: str = Field("", max_length=100_000, description="Treść notatki w Markdown (add).")
    source_id: str = Field("", description="Źródło, którego dotyczy notatka (add, opcjonalnie).")
    query: str = Field("", max_length=200, description="Filtr tekstowy (list).")
    limit: int = Field(30, ge=1, le=200, description="Liczba notatek (list).")


def _add_note(ctx: ToolContext, args: KnowledgeNotesInput) -> ToolResult:
    if not args.content.strip():
        raise ToolError("Notatka nie może być pusta.")
    knowledge = knowledge_base(ctx)
    source_id = store._uuid(args.source_id) if args.source_id else None

    async def add(database: Database) -> dict[str, Any]:
        if source_id is not None:
            async with database.session() as session:
                if (
                    await account_entry(session, KnowledgeSource, str(source_id), ctx.owner_id)
                    is None
                ):
                    raise ToolError(f"Nie znaleziono źródła {args.source_id}.")
        collection = await store.resolve_collection(
            database, args.collection or None, owner=ctx.owner_id
        )
        assert collection is not None
        note = await store.save_note(
            database, collection, title=args.title, content=args.content, source_id=source_id
        )
        error = await store.index_entry(database, knowledge, KnowledgeNote, note.id)
        return {
            "note_id": str(note.id),
            "collection_id": str(collection.id),
            "collection": collection.name,
            "title": note.title,
            "indexed": not error,
        }

    result = with_database(ctx, add)
    return ToolResult(result, f"Zapisano notatkę: {result['title'][:80]}")


def _like_pattern(query: str) -> str:
    """Wzorzec LIKE bez znaków wieloznacznych: ``%`` i ``_`` są zasłaniane, żeby zapytanie „50%”
    nie oddawało wszystkich notatek."""
    searched = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{searched}%"


def _list_notes(ctx: ToolContext, args: KnowledgeNotesInput) -> ToolResult:
    async def listing(database: Database) -> dict[str, Any]:
        statement = (
            select(KnowledgeNote)
            .join(KnowledgeCollection, KnowledgeCollection.id == KnowledgeNote.collection_id)
            .where(KnowledgeCollection.owner_id == ctx.owner_id)
            .order_by(KnowledgeNote.updated_at.desc())
            .limit(args.limit)
        )
        collection = None
        if args.collection:
            collection = await store.resolve_collection(
                database, args.collection, create=False, owner=ctx.owner_id
            )
            if collection is None:
                raise ToolError(f"Nie znaleziono kolekcji: {args.collection}")
            statement = statement.where(KnowledgeNote.collection_id == collection.id)
        if args.query.strip():
            pattern = _like_pattern(args.query)
            statement = statement.where(
                or_(
                    KnowledgeNote.title.ilike(pattern, escape="\\"),
                    KnowledgeNote.content.ilike(pattern, escape="\\"),
                )
            )
        async with database.session() as session:
            notes = (await session.scalars(statement)).all()
        return {
            "collection": collection.name if collection else None,
            "notes": [store.note_payload(note) for note in notes],
        }

    result = with_database(ctx, listing)
    return ToolResult(result, f"Notatki: {len(result['notes'])}")


@registry.register(
    "knowledge_notes",
    """Dopisuje własne wnioski do kolekcji w bazie wiedzy i oddaje je na żądanie.
Tryb action=add zapisuje notatkę (np. wnioski z badania, streszczenie źródła) w kolekcji,
action=list zwraca notatki kolekcji (lub wszystkie), opcjonalnie filtrowane tekstem. Notatki są
indeksowane razem ze źródłami.""",
    KnowledgeNotesInput,
)
def knowledge_notes(ctx: ToolContext, args: KnowledgeNotesInput) -> ToolResult:
    return _add_note(ctx, args) if args.action == "add" else _list_notes(ctx, args)


class KnowledgeReadInput(ToolInput):
    source_id: str = Field("", description="Źródło do przeczytania (pełna treść).")
    note_id: str = Field("", description="Notatka do przeczytania.")
    collection: str = Field(
        "", max_length=120, description="Kolekcja do przejrzenia (lista źródeł i notatek)."
    )
    offset: int = Field(0, ge=0, description="Od którego znaku czytać treść źródła.")
    max_chars: int = Field(30000, ge=500, le=60000, description="Ile znaków treści zwrócić.")


async def _read_source(
    session: Any, ctx: ToolContext, args: KnowledgeReadInput
) -> tuple[dict[str, Any], str]:
    source = await account_entry(session, KnowledgeSource, args.source_id, ctx.owner_id)
    if source is None:
        raise ToolError(f"Nie znaleziono źródła {args.source_id}.")
    data = store.source_payload(source)
    text = source.content[args.offset : args.offset + args.max_chars]
    end = args.offset + len(text)
    data.update(
        {
            "content": text,
            "offset": args.offset,
            "next_offset": end if end < len(source.content) else None,
        }
    )
    return data, f"Źródło: {source.title[:80]}"


async def _read_collection(
    database: Database, ctx: ToolContext, name: str
) -> tuple[dict[str, Any], str]:
    """Spis źródeł i notatek jednej kolekcji."""
    collection = await store.resolve_collection(database, name, create=False, owner=ctx.owner_id)
    if collection is None:
        raise ToolError(f"Nie znaleziono kolekcji: {name}")
    async with database.session() as session:
        sources = (
            await session.scalars(
                select(KnowledgeSource)
                .where(KnowledgeSource.collection_id == collection.id)
                .order_by(KnowledgeSource.created_at.desc())
                .limit(300)
            )
        ).all()
        notes = (
            await session.scalars(
                select(KnowledgeNote)
                .where(KnowledgeNote.collection_id == collection.id)
                .order_by(KnowledgeNote.updated_at.desc())
                .limit(300)
            )
        ).all()
    data = store.collection_payload(collection, len(sources), len(notes))
    data["source_list"] = [store.source_payload(source) for source in sources]
    data["note_list"] = [
        {"id": str(note.id), "title": note.title, "excerpt": store.excerpt(note.content)}
        for note in notes
    ]
    return data, f"Kolekcja {collection.name}: {len(sources)} źródeł, {len(notes)} notatek"


async def _list_collections(database: Database, ctx: ToolContext) -> tuple[dict[str, Any], str]:
    counts = await store.collection_counts(database)
    async with database.session() as session:
        collections = (
            await session.scalars(
                select(KnowledgeCollection)
                .where(KnowledgeCollection.owner_id == ctx.owner_id)
                .order_by(KnowledgeCollection.updated_at.desc())
            )
        ).all()
    listing = [store.collection_payload(item, *counts.get(item.id, (0, 0))) for item in collections]
    return {"collections": listing}, f"Kolekcje: {len(listing)}"


@registry.register(
    "knowledge_read",
    """Otwiera to, co leży w bazie wiedzy: zapisane źródło, notatkę, spis kolekcji albo jej \
zawartość.
Z source_id wraca treść źródła (długie czytaj częściami: offset/next_offset), z note_id —
notatka, z collection — spis źródeł i notatek kolekcji, bez parametrów — lista kolekcji.""",
    KnowledgeReadInput,
)
def knowledge_read(ctx: ToolContext, args: KnowledgeReadInput) -> ToolResult:
    async def action(database: Database) -> tuple[dict[str, Any], str]:
        async with database.session() as session:
            if args.source_id:
                return await _read_source(session, ctx, args)
            if args.note_id:
                note = await account_entry(session, KnowledgeNote, args.note_id, ctx.owner_id)
                if note is None:
                    raise ToolError(f"Nie znaleziono notatki {args.note_id}.")
                return store.note_payload(note), f"Notatka: {note.title[:80]}"
        if args.collection:
            return await _read_collection(database, ctx, args.collection)
        return await _list_collections(database, ctx)

    data, summary = with_database(ctx, action)
    return ToolResult(data, summary)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
