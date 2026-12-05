# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/server.py
# Responsibility:   Implements server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Serwer MCP (stdio) udostępniający narzędzia Nexusa sesji Claude Code CLI.

Proces uruchamia CLI na czas jednego zadania (``--mcp-config``). Zadanie
i rozmowę wskazują zmienne ``DANACO_NEXUS_2_RUN_ID`` i ``DANACO_NEXUS_2_CONVERSATION_ID``.
Narzędzia działają w puli wątków; pliki wynikowe trafiają do magazynu,
a postęp – do zdarzeń zadania odczytywanych przez interfejs.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from nexus_agent import __version__
from nexus_agent.account_services import AccountServices, default_account_services
from nexus_agent.config import get_settings
from nexus_agent.creative.browser import browser
from nexus_agent.db import ADMIN_OWNER, Conversation, Database, RunEvent
from nexus_agent.engine.incognito import KNOWLEDGE_REFUSAL, write_to_knowledge
from nexus_agent.events import EventBus
from nexus_agent.file_service import FileService
from nexus_agent.logging_setup import configure_logging
from nexus_agent.programs import machine_catalog
from nexus_agent.storage import FileStorage
from nexus_agent.tools import registry
from nexus_agent.tools.base import ToolCancelled, ToolContext, ToolError

logger = logging.getLogger("nexus.mcp")

SERVER_NAME = "nexus"
PROGRESS_MIN_INTERVAL = 0.7
#: Stała zawiera nazwę zmiennej środowiska serwera MCP: „1” oznacza konto próbne (gość). Ustawia ją
#: runner.
TRIAL_ACCOUNT_VARIABLE = "DANACO_NEXUS_2_TRIAL_ACCOUNT"
# Claude Code przekazuje identyfikator wywołania narzędzia w ``_meta`` żądania MCP – dzięki
# niemu postęp równoległych wywołań (na przykład kilku podagentów) trafia do właściwego elementu.
TOOL_USE_ID_META = "claudecode/toolUseId"


def _image_content(data: bytes) -> types.ImageContent:
    mime = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    return types.ImageContent(data=base64.standard_b64encode(data).decode("ascii"), mime_type=mime)


def _tool_use_id(params: types.CallToolRequestParams) -> str:
    """Identyfikator wywołania w sesji CLI (``_meta`` żądania), gdy klient go przekazuje."""
    meta = params.meta
    if hasattr(meta, "model_dump"):
        meta = meta.model_dump(by_alias=True)
    value = meta.get(TOOL_USE_ID_META) if isinstance(meta, dict) else None
    return value if isinstance(value, str) else ""


def _error(message: str) -> types.CallToolResult:
    return types.CallToolResult(content=[types.TextContent(text=f"Błąd: {message}")], is_error=True)


class ToolServer:
    """Klasa obsługuje żądania MCP dla jednego zadania agenta."""

    def __init__(self, services: AccountServices | None = None) -> None:
        self._settings = get_settings()
        self._services = services or default_account_services(self._settings)
        self._database = Database(self._settings.database_url)
        self._executor = ThreadPoolExecutor(max_workers=max(2, self._settings.tool_threads))
        self._run_id = uuid.UUID(os.environ["DANACO_NEXUS_2_RUN_ID"])
        conversation = os.environ.get("DANACO_NEXUS_2_CONVERSATION_ID", "")
        self._conversation_id = uuid.UUID(conversation) if conversation else None
        owner = os.environ.get("DANACO_NEXUS_2_OWNER_ID", "")
        self._owner_id = uuid.UUID(owner) if owner else ADMIN_OWNER
        # Runner ustalił raz na przebieg, czy to konto próbne (``CreditAccounting.is_guest``).
        self._guest = os.environ.get(TRIAL_ACCOUNT_VARIABLE, "") == "1"
        self._files = FileService(
            self._database, FileStorage(self._settings.files_dir), self._owner_id
        )
        self._cancel = threading.Event()
        self._events = EventBus(self._settings.redis_url)
        self._incognito: bool | None = None

    async def incognito(self) -> bool:
        """Czy zadanie pracuje w rozmowie incognito (odczyt raz na proces serwera narzędzi)."""
        if self._incognito is None:
            conversation = None
            if self._conversation_id is not None:
                async with self._database.session() as session:
                    conversation = await session.get(Conversation, self._conversation_id)
            self._incognito = bool(conversation is not None and conversation.incognito)
        return self._incognito

    async def emit(self, event_type: str, data: dict[str, Any]) -> None:
        async with self._database.session() as session:
            session.add(RunEvent(run_id=self._run_id, type=event_type, data=data))
        await self._events.notify(self._run_id)

    @staticmethod
    def instructions() -> str:
        """Funkcja zwraca instrukcję serwera narzędzi: drzewo dziedzin programów i wykaz maszyn, bez
        wykazu programów.

        Trafia do modelu kanałem instrukcji serwera MCP, nie do instrukcji systemowej; wykaz
        programów dziedziny daje dopiero ``server_programs``, szczegóły maszyny ``srodowisko``
        z operacją ``wykaz``. Powstaje przy starcie procesu, czyli dla każdego zadania od nowa.
        """
        return machine_catalog.knowledge_for_instructions()

    async def list_tools(self, _ctx: Any, _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[
                types.Tool(
                    name=definition["name"],
                    description=definition["description"],
                    input_schema=definition["input_schema"],
                )
                for definition in registry.definitions(for_agent=True)
            ]
        )

    def _context(
        self, loop: asyncio.AbstractEventLoop, name: str, tool_use_id: str = ""
    ) -> ToolContext:
        last = [0.0]
        base = {"name": name, "tool_use_id": tool_use_id} if tool_use_id else {"name": name}

        def progress(text: str) -> None:
            now = loop.time()
            if now - last[0] >= PROGRESS_MIN_INTERVAL:
                last[0] = now
                asyncio.run_coroutine_threadsafe(
                    self.emit("tool.progress", {**base, "text": text}), loop
                ).result()

        return ToolContext(
            self._settings,
            self._run_id,
            resolve_file=lambda file_id: asyncio.run_coroutine_threadsafe(
                self._files.resolve(file_id), loop
            ).result(),
            cancel=self._cancel,
            progress=progress,
            mark_indexed=lambda file_id: asyncio.run_coroutine_threadsafe(
                self._files.mark_indexed(file_id), loop
            ).result(),
            owner_id=self._owner_id,
            guest=self._guest,
            description_before_use=True,
            event=lambda type_, data: asyncio.run_coroutine_threadsafe(
                self.emit(type_, {**base, **data}), loop
            ).result(),
            check_publications=lambda address: asyncio.run_coroutine_threadsafe(
                self._services.plans.check_publication(self._owner_id, address), loop
            ).result(),
        )

    async def call_tool(
        self, _ctx: Any, params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        loop = asyncio.get_running_loop()
        try:
            if not registry.for_agent(params.name):
                # Ukryte narzędzia zostały dla modułów okna; agent pracuje programami serwera.
                raise ToolError(
                    f"Narzędzie {params.name} nie jest dostępne. Użyj programu serwera przez "
                    f"run_program."
                )
            tool = registry.get(params.name)
            arguments = tool.parse(params.arguments or {})
            if write_to_knowledge(params.name, params.arguments) and await self.incognito():
                raise ToolError(KNOWLEDGE_REFUSAL)
        except ToolError as error:
            return _error(str(error))
        context = self._context(loop, params.name, _tool_use_id(params))
        try:
            result = await loop.run_in_executor(self._executor, tool.handler, context, arguments)
            files = await self._files.store_outputs(
                self._run_id, self._conversation_id, result.files
            )
        except ToolCancelled:
            return _error("zadanie anulowane przez użytkownika")
        except ToolError as error:
            return _error(str(error))
        except Exception as error:
            logger.exception("Błąd narzędzia %s (zadanie %s)", params.name, self._run_id)
            return _error(f"błąd wewnętrzny narzędzia: {error}")
        finally:
            await loop.run_in_executor(self._executor, context.cleanup)
        payload = {"summary": result.summary, "result": result.data}
        if files:
            payload["output_files"] = [
                {"file_id": f["id"], "name": f["name"], "mime": f["mime"], "size_bytes": f["size"]}
                for f in files
            ]
        content: list[types.ContentBlock] = [
            types.TextContent(text=json.dumps(payload, ensure_ascii=False, default=str))
        ]
        content.extend(_image_content(image) for image in result.images)
        return types.CallToolResult(content=content)

    async def serve(self) -> None:
        server = Server(
            SERVER_NAME,
            version=__version__,
            instructions=self.instructions() or None,
            on_list_tools=self.list_tools,
            on_call_tool=self.call_tool,
        )
        try:
            async with stdio_server() as (read_stream, write_stream):
                await server.run(read_stream, write_stream, server.create_initialization_options())
        finally:
            self._cancel.set()
            self._executor.shutdown(wait=False, cancel_futures=True)
            # Okno przeglądarki agenta żyje przez całe zadanie (narzędzia browser_*);
            # bez tego zostałby po nim wiszący proces Chromium.
            browser().close()
            await self._events.close()
            await self._database.close()


def main() -> None:
    """Funkcja jest punktem wejścia serwera MCP."""
    settings = get_settings()
    # Jeden proces na zadanie agenta: plik dobowy zamiast rotacji, starsze pliki znikają po
    # DANACO_NEXUS_2_MCP_LOG_DAYS dniach (retencja dzienników).
    configure_logging(
        settings.logs_dir,
        "mcp",
        logging.WARNING,
        console=False,
        rotate=False,
        days=settings.mcp_log_days,
    )
    asyncio.run(ToolServer().serve())


if __name__ == "__main__":
    main()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
