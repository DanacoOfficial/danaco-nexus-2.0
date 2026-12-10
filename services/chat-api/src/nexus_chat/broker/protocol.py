# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/protocol.py
# Responsibility:   Implements protocol.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Protokół brokera WebSocket: koperta ramki, typy ramek, limity i kody zamknięcia.

Koperta to obiekt JSON `{"v": 1, "type": ..., "id": ..., "data": {...}}`; opis ramek zawiera
rozdział „Protokół brokera WebSocket” architektury czatu.
"""

import json
from dataclasses import dataclass
from typing import Any, Final

PROTOCOL_VERSION: Final = 1
#: Ramka od klienta ma najwyżej tyle bajtów.
MAX_CLIENT_FRAME_BYTES: Final = 64 * 1024
#: Klient wysyła `ping` co tyle sekund.
HEARTBEAT_SECONDS: Final = 25
#: Brak `ping` przez tyle sekund zamyka połączenie kodem 4408.
PING_TIMEOUT_SECONDS: Final = 60
#: Ramka `hello` musi nadejść w tym czasie od otwarcia połączenia.
HELLO_TIMEOUT_SECONDS: Final = 10
#: Co tyle sekund broker sprawdza ważność tokenu połączenia.
REVALIDATE_SECONDS: Final = 60
#: Kolejka wysyłki połączenia mieści tyle ramek; przepełnienie zamyka połączenie kodem 1013.
SEND_QUEUE_LIMIT: Final = 1000
#: Połączenie może wysłać najwyżej tyle ramek w oknie `FRAME_WINDOW_SECONDS`.
FRAME_LIMIT: Final = 120
FRAME_WINDOW_SECONDS: Final = 10

CLOSE_UNAUTHORIZED: Final = 4401
CLOSE_FORBIDDEN: Final = 4403
CLOSE_PING_TIMEOUT: Final = 4408
CLOSE_FRAME_TOO_LARGE: Final = 4413
CLOSE_RATE_LIMITED: Final = 4429
CLOSE_OVERLOADED: Final = 1013
CLOSE_RESTART: Final = 1012

CLIENT_TYPES: Final = frozenset({"hello", "send", "read", "typing", "ping", "reauth"})
EVENT_KINDS: Final = (
    "message.sent",
    "message.edited",
    "message.deleted",
    "member.added",
    "member.removed",
    "conversation.updated",
    "receipt.updated",
)
TYPING_STATES: Final = frozenset({"started", "stopped"})


class FrameError(ValueError):
    """Ramka od klienta jest niepoprawna; połączenie zostaje, a klient dostaje ramkę `error`."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class ClientFrame:
    """Klasa opisuje odczytaną ramkę od klienta."""

    type: str
    data: dict[str, Any]
    id: str | None


def encode(frame_type: str, data: dict[str, Any], frame_id: str | None = None) -> str:
    """Funkcja buduje tekst ramki serwera; `frame_id` powtarza identyfikator korelacji klienta."""
    envelope: dict[str, Any] = {"v": PROTOCOL_VERSION, "type": frame_type, "data": data}
    if frame_id is not None:
        envelope["id"] = frame_id
    return json.dumps(envelope, separators=(",", ":"), ensure_ascii=False, default=str)


def decode(text: str) -> ClientFrame:
    """Funkcja odczytuje ramkę klienta i sprawdza kopertę; błąd zgłasza wyjątkiem `FrameError`."""
    try:
        envelope = json.loads(text)
    except json.JSONDecodeError as error:
        raise FrameError("invalid-frame", "Ramka nie jest poprawnym JSON.") from error
    if not isinstance(envelope, dict) or envelope.get("v") != PROTOCOL_VERSION:
        raise FrameError("unsupported-version", "Ramka nie ma wersji protokołu 1.")
    frame_type = envelope.get("type")
    if frame_type not in CLIENT_TYPES:
        raise FrameError("unknown-type", "Nieznany typ ramki.")
    data = envelope.get("data", {})
    frame_id = envelope.get("id")
    if not isinstance(data, dict) or (frame_id is not None and not isinstance(frame_id, str)):
        raise FrameError("invalid-frame", "Pole `data` musi być obiektem, a `id` tekstem.")
    return ClientFrame(type=frame_type, data=data, id=frame_id)


def text_field(data: dict[str, Any], name: str) -> str:
    """Funkcja zwraca niepuste pole tekstowe ramki albo zgłasza `FrameError`."""
    value = data.get(name)
    if not isinstance(value, str) or not value:
        raise FrameError("invalid-frame", f"Pole `{name}` musi być niepustym tekstem.")
    return value


def int_field(data: dict[str, Any], name: str) -> int:
    """Funkcja zwraca nieujemne pole liczbowe ramki albo zgłasza `FrameError`."""
    value = data.get(name)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise FrameError("invalid-frame", f"Pole `{name}` musi być nieujemną liczbą całkowitą.")
    return value


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
