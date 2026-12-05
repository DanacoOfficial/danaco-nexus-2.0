# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/mcp_bridge.py
# Responsibility:   Implements mcp_bridge.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Most do serwera MCP dla procesu CLI zamkniętego w piaskownicy.

Serwer MCP (``nexus_agent.tools.server``) potrzebuje kodu Nexusa, środowiska Pythona i bazy
danych — czyli dokładnie tego, czego agent widzieć nie może. Dlatego nie uruchamia go CLI
wewnątrz piaskownicy, tylko serwer na zewnątrz: w katalogu roboczym zadania powstaje
gniazdo uniksowe, a w piaskownicy stoi kilkunastowierszowa przelotka w Node, która łączy
standardowe wejście/wyjście z tym gniazdem.

Z punktu widzenia CLI nic się nie zmienia — to nadal serwer MCP „stdio”. Z punktu widzenia
agenta kod Nexusa nie istnieje: w jego przestrzeni montowań nie ma ani źródeł, ani
środowiska Pythona, którym dałoby się je uruchomić.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

SOCKET_NAME = "mcp.sock"
PASSTHROUGHS_NAME = "most-mcp.mjs"
# Ścieżka gniazda uniksowego mieści się w ~108 bajtach (``sun_path``), a katalog zadania
# leży głęboko — w testach i przy dłuższym katalogu danych limit pękał („AF_UNIX path too
# long”). Gniazdo dostaje więc własny, krótki katalog; do piaskownicy wchodzi jako osobne
# montowanie pod tą samą ścieżką.
SOCKETS_DIRECTORY = Path(tempfile.gettempdir()) / "nexus-mcp"

# Funkcja jest przelotką: stdin trafia do gniazda, a gniazdo do stdout. Nie robi nic więcej i nie
# daje żadnego dostępu do plików.
PASSTHROUGH = """\
import net from "node:net";

const gniazdo = process.argv[2];
const polaczenie = net.connect(gniazdo);
polaczenie.on("error", (blad) => {
  process.stderr.write(`most MCP: ${blad.message}\\n`);
  process.exit(1);
});
process.stdin.pipe(polaczenie);
polaczenie.pipe(process.stdout);
process.stdin.on("end", () => polaczenie.end());
polaczenie.on("close", () => process.exit(0));
"""


class McpBridge:
    """Nasłuch gniazda, który każde połączenie obsługuje osobnym procesem serwera MCP."""

    def __init__(self, run_dir: Path, env: dict[str, str]) -> None:
        SOCKETS_DIRECTORY.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._directory = Path(tempfile.mkdtemp(dir=SOCKETS_DIRECTORY))
        self._socket = self._directory / SOCKET_NAME
        self._passthrough = run_dir / PASSTHROUGHS_NAME
        self._env = env
        self._server: asyncio.AbstractServer | None = None
        self._processes: set[asyncio.subprocess.Process] = set()

    @property
    def socket_directory(self) -> Path:
        """Funkcja zwraca katalog gniazda, który należy wpuścić w piaskownicę (poza katalogiem
        zadania)."""
        return self._directory

    @property
    def sock(self) -> Path:
        """Ścieżka gniazda (widoczna także w piaskownicy — katalog zadania jest montowany)."""
        return self._socket

    @property
    def passthrough(self) -> Path:
        """Ścieżka skryptu przelotki uruchamianego przez CLI w piaskownicy."""
        return self._passthrough

    async def start(self) -> None:
        """Zapisuje przelotkę i otwiera nasłuch gniazda."""
        self._passthrough.write_text(PASSTHROUGH, encoding="utf-8")
        with contextlib.suppress(FileNotFoundError):
            self._socket.unlink()
        self._server = await asyncio.start_unix_server(self._obsluz, path=str(self._socket))
        # Gniazdo należy do procesu serwera; nikt poza piaskownicą zadania go nie potrzebuje.
        with contextlib.suppress(OSError):
            os.chmod(self._socket, 0o600)

    async def _obsluz(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Jedno połączenie CLI = jeden proces serwera MCP poza piaskownicą."""
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "nexus_agent.tools.server",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=None,
            env=self._env,
        )
        self._processes.add(process)
        try:
            await asyncio.gather(
                self._rewrite(reader, process.stdin),
                self._rewrite(process.stdout, writer),
            )
        finally:
            self._processes.discard(process)
            if process.returncode is None:
                with contextlib.suppress(ProcessLookupError):
                    process.terminate()
            with contextlib.suppress(Exception):
                await asyncio.wait_for(process.wait(), timeout=5)
            with contextlib.suppress(Exception):
                writer.close()

    @staticmethod
    async def _rewrite(
        source: asyncio.StreamReader | None, target: asyncio.StreamWriter | None
    ) -> None:
        """Przepisuje strumień bajtów do końca; zamknięcie po jednej stronie kończy przepływ."""
        if source is None or target is None:
            return
        try:
            while True:
                portion = await source.read(65536)
                if not portion:
                    break
                target.write(portion)
                await target.drain()
        except (ConnectionResetError, BrokenPipeError):
            pass
        finally:
            with contextlib.suppress(Exception):
                target.close()

    async def close(self) -> None:
        """Zamyka nasłuch i kończy procesy serwera MCP, które jeszcze działają."""
        if self._server is not None:
            self._server.close()
            with contextlib.suppress(Exception):
                await self._server.wait_closed()
            self._server = None
        for process in list(self._processes):
            if process.returncode is None:
                with contextlib.suppress(ProcessLookupError):
                    process.kill()
        self._processes.clear()
        shutil.rmtree(self._directory, ignore_errors=True)


def config_via_bridge(bridge: McpBridge, node: str, server_name: str) -> dict[str, object]:
    """Funkcja zwraca konfigurację ``--mcp-config`` wskazującą przelotkę zamiast serwera MCP
    wprost."""
    return {
        "mcpServers": {
            server_name: {
                "type": "stdio",
                "command": node,
                "args": [str(bridge.passthrough), str(bridge.sock)],
                "env": {},
            }
        }
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
