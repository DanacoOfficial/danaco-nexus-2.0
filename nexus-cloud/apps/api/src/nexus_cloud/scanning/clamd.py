# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Klient demona ClamAV przez gniazdo uniksowe (polecenia zakończone bajtem zerowym)."""

import asyncio

PING_COMMAND = b"zPING\0"
PING_REPLY = b"PONG\0"
DEFAULT_TIMEOUT_SECONDS = 3.0


async def ping(socket_path: str, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> bool:
    """`True`, gdy demon odpowiada `PONG`; brak gniazda, odmowa i milczenie dają `False`."""
    try:
        async with asyncio.timeout(timeout):
            reader, writer = await asyncio.open_unix_connection(socket_path)
            try:
                writer.write(PING_COMMAND)
                await writer.drain()
                return await reader.readuntil(b"\0") == PING_REPLY
            finally:
                writer.close()
    except (OSError, TimeoutError, asyncio.IncompleteReadError):
        return False
