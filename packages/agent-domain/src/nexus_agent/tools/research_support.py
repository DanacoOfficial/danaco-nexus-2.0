# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/research_support.py
# Responsibility:   Implements research_support.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólne funkcje narzędzi Research: baza z wątku narzędzia, pobieranie stron, klucz Semantic
Scholar."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from nexus_agent.db import Database
from nexus_agent.db.research_models import (
    KnowledgeCollection,
    KnowledgeNote,
    KnowledgeSource,
)
from nexus_agent.research import store
from nexus_agent.research.web import fetch_page
from nexus_agent.research.web_safety import FetchError
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
)


async def account_entry[W: (KnowledgeSource, KnowledgeNote)](
    session: Any, model: type[W], identifier: str, owner: uuid.UUID
) -> W | None:
    """Źródło albo notatka — wyłącznie z kolekcji konta, dla którego pracuje agent.

    Bez tej kontroli agent dowolnego konta czytał cudze źródła i notatki po samym numerze.
    """
    entry = await session.get(model, store._uuid(identifier) or uuid.UUID(int=0))
    if entry is None:
        return None
    collection = await session.get(KnowledgeCollection, entry.collection_id)
    return entry if collection is not None and collection.owner_id == owner else None


def with_database[T](ctx: ToolContext, action: Callable[[Database], Awaitable[T]]) -> T:
    """Wykonuje operację na bazie danych z wątku narzędzia (własna pętla i połączenie)."""

    async def run() -> T:
        database = Database(ctx.settings.database_url)
        try:
            return await action(database)
        finally:
            await database.close()

    return asyncio.run(run())


def s2_key(ctx: ToolContext) -> str:
    """Klucz API Semantic Scholar z pliku (pusty, gdy nie zapisano)."""
    try:
        return ctx.settings.research_semantic_scholar_key_file.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def fetch_source(ctx: ToolContext, url: str) -> Any:
    settings = ctx.settings
    try:
        return fetch_page(
            url,
            max_bytes=settings.research_page_max_mb * 1024 * 1024,
            max_chars=settings.research_page_max_chars,
            timeout=settings.research_fetch_timeout_s,
        )
    except FetchError as error:
        raise ToolError(str(error)) from error

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
