# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/socket_server.py
# Responsibility:   Implements socket_server.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Serwer asyncio we własnym wątku na czas jednego procesu w sandboxie.

Moduł jest wspólną podstawą proxy sieci (``network_proxy``) i relay bramy modeli
(``model_gateway``). Serwer słucha na gnieździe uniksowym (sandbox bez sieci hosta) albo na
losowym porcie TCP pętli zwrotnej (proces poza sandboxem albo sandbox z siecią hosta).
"""

from __future__ import annotations

import asyncio
import contextlib
import threading
from pathlib import Path
from typing import Self

#: Serwer czeka na nagłówki żądania najwyżej tyle sekund.
HEADERS_TIME_S = 30

#: Nagłówki żądania mają najwyżej tyle bajtów.
MAX_HEADERS = 64 * 1024

LOOPBACK = "127.0.0.1"


async def pump(source: asyncio.StreamReader, target: asyncio.StreamWriter) -> None:
    """Funkcja przepisuje strumień do końca i zamyka stronę docelową."""
    try:
        while data := await source.read(65536):
            target.write(data)
            await target.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        with contextlib.suppress(Exception):
            target.close()


async def read_headers(reader: asyncio.StreamReader) -> bytes | None:
    """Funkcja zwraca nagłówki żądania HTTP z pustym wierszem końcowym albo ``None``, gdy
    połączenie zostało zerwane lub czas minął."""
    try:
        return await asyncio.wait_for(
            reader.readuntil(b"\r\n\r\n"), timeout=HEADERS_TIME_S
        )
    except (
        asyncio.IncompleteReadError,
        asyncio.LimitOverrunError,
        TimeoutError,
        ConnectionError,
    ):
        return None


async def respond(
    writer: asyncio.StreamWriter, code: int, text: str, reason: str
) -> None:
    """Funkcja wysyła krótką odpowiedź tekstową i zamyka połączenie."""
    content = (text + "\n").encode("utf-8")
    writer.write(
        f"HTTP/1.1 {code} {reason}\r\nContent-Type: text/plain; charset=utf-8\r\n"
        f"Content-Length: {len(content)}\r\nConnection: close\r\n\r\n".encode("latin-1")
        + content
    )
    with contextlib.suppress(Exception):
        await writer.drain()
        writer.close()


class ThreadedServer:
    """Serwer asyncio we własnym wątku; podklasa obsługuje połączenie w ``_handle``.

    ``sock`` wskazuje gniazdo uniksowe (prawa 0600); bez niego serwer słucha na losowym porcie
    pętli zwrotnej, a numer portu podaje ``port`` po starcie.
    """

    #: Atrybut podaje nazwę wątku i nazwę w dzienniku.
    name = "serwer-gniazda"

    def __init__(self, sock: Path | None) -> None:
        self.sock = sock
        self.port = 0
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()

    def __enter__(self) -> Self:
        self._before_start()
        self._thread = threading.Thread(target=self._start, name=self.name, daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=10):
            raise OSError(f"{self.name} nie wystartował")
        return self

    def __exit__(self, *_: object) -> None:
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread is not None:
            self._thread.join(timeout=10)
        if self.sock is not None:
            with contextlib.suppress(FileNotFoundError):
                self.sock.unlink()
        self._after_stop()

    def _before_start(self) -> None:
        """Przygotowanie przed startem wątku; podklasa może je rozszerzyć."""

    def _after_stop(self) -> None:
        """Podsumowanie po zatrzymaniu; podklasa może je rozszerzyć."""

    async def _handle(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        raise NotImplementedError

    def _start(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        if self.sock is not None:
            server = self._loop.run_until_complete(
                asyncio.start_unix_server(self._handle, path=str(self.sock))
            )
            self.sock.chmod(0o600)
        else:
            server = self._loop.run_until_complete(
                asyncio.start_server(self._handle, LOOPBACK, 0)
            )
            self.port = server.sockets[0].getsockname()[1]
        self._ready.set()
        try:
            self._loop.run_forever()
        finally:
            server.close()
            for task in asyncio.all_tasks(self._loop):
                task.cancel()
            with contextlib.suppress(Exception):
                self._loop.run_until_complete(asyncio.sleep(0))
            self._loop.close()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
