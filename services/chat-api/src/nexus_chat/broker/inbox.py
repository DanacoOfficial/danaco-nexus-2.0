# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/inbox.py
# Responsibility:   Implements inbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Skrzynki zdarzeń kont w Valkey: strumień `chat:inbox:{sub}` i kanał budzenia `chat.wake.{sub}`.

Strumień skrzynki jest odtwarzalny z PostgreSQL, więc jego utrata kosztuje klienta jedną
synchronizację REST (`resync_required`), a nie utratę wiadomości.
"""

import json
from collections.abc import Iterable
from typing import Any, Final, Literal

from valkey.asyncio import Valkey

#: Strumień skrzynki przechowuje około tylu ostatnich wpisów.
INBOX_MAXLEN: Final = 2000
#: Strumień skrzynki bez nowych wpisów wygasa po tylu sekundach (7 dni).
INBOX_TTL_SECONDS: Final = 7 * 24 * 3600
#: Treść wiadomości kanału budzenia, która oznacza nowe wpisy w strumieniu.
WAKE: Final = "wake"
#: Odczyt wznowienia zwraca najwyżej tyle wpisów naraz.
READ_BATCH: Final = 200

ResumeState = Literal["resumed", "stream_trimmed", "stream_lost"]


def inbox_key(sub: str) -> str:
    return f"chat:inbox:{sub}"


def wake_channel(sub: str) -> str:
    return f"chat.wake.{sub}"


async def deliver(valkey: Valkey, recipients: Iterable[str], event: dict[str, Any]) -> None:
    """Funkcja dopisuje zdarzenie do skrzynek odbiorców i budzi procesy trzymające ich
    połączenia; wszystkie polecenia idą jednym potokiem."""
    payload = json.dumps(event, separators=(",", ":"), ensure_ascii=False, default=str)
    pipe = valkey.pipeline(transaction=False)
    targets = list(dict.fromkeys(recipients))
    for sub in targets:
        pipe.xadd(inbox_key(sub), {"event": payload}, maxlen=INBOX_MAXLEN, approximate=True)
        pipe.expire(inbox_key(sub), INBOX_TTL_SECONDS)
    for sub in targets:
        pipe.publish(wake_channel(sub), WAKE)
    if targets:
        await pipe.execute()


async def signal(valkey: Valkey, recipients: Iterable[str], frame: str) -> None:
    """Funkcja przekazuje ulotną ramkę (`typing`, `presence`) bez zapisu w skrzynce."""
    pipe = valkey.pipeline(transaction=False)
    targets = list(dict.fromkeys(recipients))
    for sub in targets:
        pipe.publish(wake_channel(sub), frame)
    if targets:
        await pipe.execute()


async def latest_id(valkey: Valkey, sub: str) -> str:
    """Funkcja zwraca identyfikator ostatniego wpisu skrzynki albo `0-0` dla pustej skrzynki."""
    entries = await valkey.xrevrange(inbox_key(sub), count=1)
    return str(entries[0][0]) if entries else "0-0"


def _stream_id(value: str) -> tuple[int, int]:
    first, _, second = value.partition("-")
    return int(first), int(second or 0)


async def resume_state(valkey: Valkey, sub: str, resume_from: str) -> ResumeState:
    """Funkcja ocenia, czy skrzynka zawiera wszystkie wpisy po `resume_from`.

    Brak strumienia albo identyfikator nowszy niż ostatni nadany oznacza utratę strumienia
    (wygaśnięcie albo restart Valkey); usunięty przez przycięcie wpis nowszy niż `resume_from`
    oznacza lukę.
    """
    try:
        wanted = _stream_id(resume_from)
    except ValueError:
        return "stream_lost"
    if not await valkey.exists(inbox_key(sub)):
        return "stream_lost"
    info = await valkey.xinfo_stream(inbox_key(sub))
    if wanted > _stream_id(str(info.get("last-generated-id", "0-0"))):
        return "stream_lost"
    if _stream_id(str(info.get("max-deleted-entry-id", "0-0"))) > wanted:
        return "stream_trimmed"
    return "resumed"


async def read_after(valkey: Valkey, sub: str, after: str) -> list[tuple[str, dict[str, Any]]]:
    """Funkcja zwraca wpisy skrzynki po identyfikatorze `after` jako pary (identyfikator,
    zdarzenie)."""
    entries = await valkey.xrange(inbox_key(sub), min=f"({after}", count=READ_BATCH)
    found: list[tuple[str, dict[str, Any]]] = []
    for entry_id, fields in entries:
        try:
            found.append((str(entry_id), json.loads(fields["event"])))
        except (KeyError, ValueError):
            continue
    return found


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
