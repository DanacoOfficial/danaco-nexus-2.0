# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/scanning/clamd.py
# Responsibility:   Implements clamd.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klient demona ClamAV przez gniazdo uniksowe (polecenia zakończone bajtem zerowym)."""

import asyncio

PING_COMMAND = b"zPING\0"
PING_REPLY = b"PONG\0"
DEFAULT_TIMEOUT_SECONDS = 3.0
INSTREAM_COMMAND = b"zINSTREAM\0"

#: Skan przesyła treść do demona kawałkami najwyżej tej wielkości (bajty).
SCAN_CHUNK = 1024 * 1024

#: Skan pliku trwa najwyżej tyle sekund.
SCAN_TIMEOUT_SECONDS = 120.0


class ScanUnavailable(Exception):
    """Wyjątek oznacza demona, który nie odpowiedział albo zgłosił błąd skanu."""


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


async def scan(
    socket_path: str, content: bytes, timeout: float = SCAN_TIMEOUT_SECONDS
) -> str | None:
    """Funkcja skanuje treść poleceniem ``zINSTREAM`` i zwraca nazwę sygnatury albo ``None``.

    Brak demona, przekroczenie czasu, przekroczenie ``StreamMaxLength`` i każda odpowiedź inna niż
    ``OK`` albo ``FOUND`` dają ``ScanUnavailable``: zapis bez skanu nie jest dozwolony.
    """
    try:
        async with asyncio.timeout(timeout):
            reader, writer = await asyncio.open_unix_connection(socket_path)
            try:
                writer.write(INSTREAM_COMMAND)
                for start in range(0, len(content), SCAN_CHUNK):
                    chunk = content[start : start + SCAN_CHUNK]
                    writer.write(len(chunk).to_bytes(4, "big") + chunk)
                    await writer.drain()
                writer.write((0).to_bytes(4, "big"))
                await writer.drain()
                reply = (await reader.readuntil(b"\0")).rstrip(b"\0").decode("utf-8", "replace")
            finally:
                writer.close()
    except (OSError, TimeoutError, asyncio.IncompleteReadError) as error:
        raise ScanUnavailable("demon ClamAV nie odpowiedział") from error
    verdict = reply.removeprefix("stream:").strip()
    if verdict == "OK":
        return None
    if verdict.endswith(" FOUND"):
        return verdict.removesuffix(" FOUND").strip()
    raise ScanUnavailable("demon ClamAV zgłosił błąd skanu")


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
