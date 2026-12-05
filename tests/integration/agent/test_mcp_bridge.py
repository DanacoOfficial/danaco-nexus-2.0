# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_mcp_bridge.py
# Responsibility:   Implements test_mcp_bridge.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Most do serwera MCP: przelotka w piaskownicy ↔ gniazdo ↔ serwer narzędzi na zewnątrz.

Ten moduł jest jedynym wejściem agenta do narzędzi, kiedy działa piaskownica — i był
jedynym plikiem w `nexus/agent/`, którego żaden test nie dotykał. Testy w `test_agent.py`
pracują z `sandbox_enabled=False`, więc idą serwerem MCP wprost i mostu nie widzą.

Sprawdzamy całą drogę naprawdę: klient MCP uruchamia przelotkę w Node dokładnie tym
poleceniem, które trafia do `--mcp-config`, przelotka łączy się z gniazdem, most stawia
po drugiej stronie proces serwera narzędzi. Dodatkowo — granice: gniazdo poza katalogiem
zadania, prawa 0600, sprzątanie po zamknięciu.
"""

from __future__ import annotations

import os
import shutil
import sys
import uuid
from pathlib import Path

import pytest
from nexus_agent.sandbox import mcp_bridge

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="gniazda uniksowe")

NODE = shutil.which("node")


def _environment(tmp_path: Path) -> dict[str, str]:
    return {
        **os.environ,
        "DANACO_NEXUS_2_DATABASE_URL": f"sqlite+aiosqlite:///{(tmp_path / 'most.db').as_posix()}",
        "DANACO_NEXUS_2_DATA_DIR": str(tmp_path / "dane"),
        "DANACO_NEXUS_2_RUN_ID": str(uuid.uuid4()),
        "DANACO_NEXUS_2_CONVERSATION_ID": str(uuid.uuid4()),
        "DANACO_NEXUS_2_OWNER_ID": str(uuid.uuid4()),
    }


@pytest.mark.asyncio
async def test_bridge_places_socket_outside_task_directory(tmp_path: Path) -> None:
    run_dir = tmp_path / "bieg"
    run_dir.mkdir()
    bridge = mcp_bridge.McpBridge(run_dir, _environment(tmp_path))
    await bridge.start()
    try:
        assert bridge.passthrough == run_dir / mcp_bridge.PASSTHROUGHS_NAME
        assert bridge.passthrough.read_text(encoding="utf-8") == mcp_bridge.PASSTHROUGH
        assert bridge.sock.exists()
        # Gniazdo leży poza katalogiem zadania: ścieżka `sun_path` ma ~108 bajtów, a katalog
        # zadania bywa głęboki. Do piaskownicy wchodzi jako osobne montowanie.
        assert run_dir not in bridge.sock.parents
        assert bridge.socket_directory.parent == mcp_bridge.SOCKETS_DIRECTORY
        assert oct(bridge.sock.stat().st_mode)[-3:] == "600"
    finally:
        await bridge.close()
    assert not bridge.socket_directory.exists()


def test_config_points_to_passthrough_not_server(tmp_path: Path) -> None:
    run_dir = tmp_path / "bieg"
    run_dir.mkdir()
    bridge = mcp_bridge.McpBridge(run_dir, {})
    config = mcp_bridge.config_via_bridge(bridge, "/usr/bin/node", "nexus")
    server = config["mcpServers"]["nexus"]  # type: ignore[index]
    assert server["command"] == "/usr/bin/node"
    assert server["args"] == [str(bridge.passthrough), str(bridge.sock)]
    # Przelotka nie dostaje żadnej zmiennej: konfiguracja Nexusa zostaje po stronie serwera.
    assert server["env"] == {}
    assert server["type"] == "stdio"
    shutil.rmtree(bridge.socket_directory, ignore_errors=True)


@pytest.mark.skipif(NODE is None, reason="przelotka wymaga Node")
@pytest.mark.asyncio
async def test_tools_arrive_through_bridge(tmp_path: Path) -> None:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    run_dir = tmp_path / "bieg"
    run_dir.mkdir()
    bridge = mcp_bridge.McpBridge(run_dir, _environment(tmp_path))
    await bridge.start()
    try:
        # type: ignore[index]
        server = mcp_bridge.config_via_bridge(bridge, NODE, "nexus")["mcpServers"]["nexus"]
        parametry = StdioServerParameters(
            command=server["command"], args=server["args"], env=dict(os.environ)
        )
        async with stdio_client(parametry) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
        names = {tool.name for tool in tools.tools}
        assert names, "most nie przepuścił wykazu narzędzi"
        assert "run_program" in names
        assert "write_document" not in names, "ukryte narzędzia nie przechodzą przez most"
    finally:
        await bridge.close()
    assert not bridge.socket_directory.exists()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
