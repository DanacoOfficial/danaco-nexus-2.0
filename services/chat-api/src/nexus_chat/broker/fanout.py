# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/fanout.py
# Responsibility:   Implements fanout.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rozsyłanie na żywo po zatwierdzeniu transakcji: zdarzenia rozmów, potwierdzenia odczytu,
„pisze…” i obecność.

Błąd ulotnej instancji Valkey nie cofa zapisu: zmiana jest już w PostgreSQL, a klient uzupełni ją
synchronizacją REST, więc funkcje rejestrują błąd i kończą pracę bez wyjątku.
"""

import inspect
import logging
from collections.abc import Awaitable, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any, Final

from valkey.exceptions import ValkeyError

from nexus_chat.broker import inbox
from nexus_chat.broker.protocol import FrameError, encode
from nexus_chat.repository import conversations as conversation_store
from nexus_chat.repository import user_settings
from nexus_chat.repository.messages import Message
from nexus_chat.runtime import Runtime

log = logging.getLogger(__name__)

#: Wpis „pisze…” wygasa po tylu sekundach bez odświeżenia.
TYPING_TTL_SECONDS: Final = 8
#: Wpis obecności połączenia wygasa po tylu sekundach bez `ping`.
PRESENCE_TTL_SECONDS: Final = 90
#: Zdarzenie `chat.conversation.read` dla pary (konto, rozmowa) powstaje najwyżej raz na tyle sekund.
READ_EVENT_INTERVAL_SECONDS: Final = 5


async def should_announce_read(runtime: Runtime, sub: str, conversation_id: str) -> bool:
    """Funkcja zezwala na zdarzenie odczytu, gdy centrum powiadomień oznaczyło nieprzeczytane
    powiadomienie i od poprzedniego zdarzenia minęło `READ_EVENT_INTERVAL_SECONDS`."""
    try:
        if not await runtime.cache.exists(f"chat:notified:{sub}:{conversation_id}"):
            return False
        throttle = f"chat:read-event:{sub}:{conversation_id}"
        return bool(await runtime.cache.set(throttle, "1", nx=True, ex=READ_EVENT_INTERVAL_SECONDS))
    except ValkeyError:
        log.warning("odczyt znacznika powiadomienia nie powiódł się")
        return False


async def _settle[T](result: Awaitable[T] | T) -> T:
    """Funkcja czeka na wynik polecenia Valkey, którego typ w bibliotece obejmuje obie odmiany
    klienta (synchroniczną i asynchroniczną)."""
    if inspect.isawaitable(result):
        return await result
    return result


def message_payload(message: Message) -> dict[str, Any]:
    """Funkcja zwraca wiadomość w postaci pola `payload` ramki `event`."""
    payload = asdict(message)
    for name in ("created_at", "edited_at", "deleted_at"):
        value = payload[name]
        payload[name] = value.isoformat() if isinstance(value, datetime) else None
    return payload


async def _member_ids(runtime: Runtime, conversation_id: str) -> list[str]:
    async with runtime.sessions() as session:
        found = await conversation_store.members(session, conversation_id)
    return [member.user_id for member in found]


async def conversation_event(
    runtime: Runtime,
    conversation_id: str,
    kind: str,
    seq: int,
    payload: dict[str, Any],
    recipients: Sequence[str] | None = None,
    also: Sequence[str] = (),
) -> None:
    """Funkcja dopisuje zdarzenie rozmowy do skrzynek członków albo wskazanych `recipients`;
    `also` dodaje konta spoza listy członków (na przykład usuniętego członka)."""
    try:
        targets = (
            list(recipients)
            if recipients is not None
            else await _member_ids(runtime, conversation_id)
        )
        targets.extend(also)
        event = {"kind": kind, "conversation_id": conversation_id, "seq": seq, "payload": payload}
        await inbox.deliver(runtime.cache, targets, event)
    except ValkeyError:
        log.warning("rozsyłanie zdarzenia %s rozmowy %s nie powiodło się", kind, conversation_id)


async def conversation_changed(
    runtime: Runtime,
    conversation_id: str,
    change: str,
    recipients: Sequence[str] | None = None,
    also: Sequence[str] = (),
) -> None:
    """Funkcja rozsyła `conversation.updated`; klient po tym zdarzeniu odczytuje rozmowę przez
    REST."""
    await conversation_event(
        runtime,
        conversation_id,
        "conversation.updated",
        0,
        {"change": change},
        recipients=recipients,
        also=also,
    )


async def receipt(runtime: Runtime, conversation_id: str, sub: str, seq: int) -> None:
    """Funkcja rozsyła kursor odczytu: wszystkim członkom, gdy konto pokazuje potwierdzenia
    odczytu, a w przeciwnym razie tylko innym urządzeniom tego konta."""
    async with runtime.sessions() as session:
        privacy = await user_settings.privacy(session, sub)
        found = await conversation_store.members(session, conversation_id)
    targets = [member.user_id for member in found] if privacy.read_receipts else [sub]
    await conversation_event(
        runtime,
        conversation_id,
        "receipt.updated",
        seq,
        {"user_id": sub, "last_read_seq": seq},
        recipients=targets,
    )


async def typing(runtime: Runtime, sub: str, conversation_id: str, state: str) -> None:
    """Funkcja zapisuje i rozsyła stan „pisze…” innym aktywnym członkom rozmowy."""
    members = await _member_ids(runtime, conversation_id)
    if sub not in members:
        raise FrameError("not-found", "Nie ma takiej rozmowy.")
    key = f"chat:typing:{conversation_id}"
    try:
        if state == "started":
            await _settle(runtime.cache.hset(key, sub, datetime.now(UTC).isoformat()))
            await runtime.cache.expire(key, TYPING_TTL_SECONDS)
        else:
            await _settle(runtime.cache.hdel(key, sub))
        frame = encode(
            "typing", {"conversation_id": conversation_id, "state": state, "user_id": sub}
        )
        await inbox.signal(runtime.cache, [m for m in members if m != sub], frame)
    except ValkeyError:
        log.warning("rozsyłanie stanu pisania w rozmowie %s nie powiodło się", conversation_id)


def _presence_key(sub: str) -> str:
    return f"chat:presence:{sub}"


async def is_online(runtime: Runtime, sub: str) -> bool:
    """Funkcja mówi, czy konto ma otwarte połączenie z brokerem (wpis obecności nie wygasł)."""
    try:
        return bool(await runtime.cache.exists(_presence_key(sub)))
    except ValkeyError:
        return False


async def _announce_presence(runtime: Runtime, sub: str, state: str) -> None:
    async with runtime.sessions() as session:
        privacy = await user_settings.privacy(session, sub)
        if not privacy.presence_visible:
            return
        targets = await conversation_store.peers(session, sub)
    seen = datetime.now(UTC).isoformat() if privacy.last_seen_visible else None
    frame = encode("presence", {"user_id": sub, "state": state, "last_seen_at": seen})
    await inbox.signal(runtime.cache, targets, frame)


async def connected(runtime: Runtime, sub: str, connection_id: str) -> None:
    """Funkcja zapisuje obecność połączenia; pierwsze połączenie konta ogłasza stan `online`."""
    try:
        key = _presence_key(sub)
        await _settle(runtime.cache.hset(key, connection_id, datetime.now(UTC).isoformat()))
        await runtime.cache.expire(key, PRESENCE_TTL_SECONDS)
        if await _settle(runtime.cache.hlen(key)) == 1:
            await _announce_presence(runtime, sub, "online")
    except ValkeyError:
        log.warning("zapis obecności połączenia nie powiódł się")


async def heartbeat(runtime: Runtime, sub: str, connection_id: str) -> None:
    """Funkcja odświeża wpis obecności połączenia po ramce `ping`."""
    try:
        key = _presence_key(sub)
        await _settle(runtime.cache.hset(key, connection_id, datetime.now(UTC).isoformat()))
        await runtime.cache.expire(key, PRESENCE_TTL_SECONDS)
    except ValkeyError:
        log.warning("odświeżenie obecności połączenia nie powiodło się")


async def disconnected(runtime: Runtime, sub: str, connection_id: str) -> None:
    """Funkcja usuwa obecność połączenia; ostatnie połączenie konta ogłasza stan `offline`."""
    try:
        key = _presence_key(sub)
        await _settle(runtime.cache.hdel(key, connection_id))
        if await _settle(runtime.cache.hlen(key)) == 0:
            await _announce_presence(runtime, sub, "offline")
    except ValkeyError:
        log.warning("usunięcie obecności połączenia nie powiodło się")


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
