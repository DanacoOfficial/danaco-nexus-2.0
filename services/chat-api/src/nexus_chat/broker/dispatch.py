# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/dispatch.py
# Responsibility:   Implements dispatch.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Obsługa ramek klienta po powitaniu: `send`, `read`, `typing`, `ping` i `reauth`.

Ramki `send` i `read` wywołują te same funkcje usługi co trasy REST, więc reguły członkostwa,
blokad i idempotencji są wspólne dla obu dróg.
"""

import time
import uuid
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from nexus_api_contracts import tokens
from nexus_api_contracts.problems import ProblemError

from nexus_chat import auth
from nexus_chat.broker import fanout, protocol
from nexus_chat.broker.protocol import ClientFrame, FrameError, int_field, text_field
from nexus_chat.service import messages
from nexus_chat.service.conversations import Actor

if TYPE_CHECKING:
    from nexus_chat.broker.connection import Connection

#: Ramka `send` wskazuje najwyżej tyle wzmianek.
MAX_MENTIONS = 50


def _uuid_field(data: dict[str, Any], name: str) -> str:
    try:
        return str(uuid.UUID(text_field(data, name)))
    except ValueError as error:
        raise FrameError(
            "invalid-frame", f"Pole `{name}` musi być identyfikatorem UUID."
        ) from error


def _draft(data: dict[str, Any]) -> messages.Draft:
    body = data.get("body")
    if not isinstance(body, str):
        raise FrameError("invalid-frame", "Pole `body` musi być tekstem.")
    mentions = data.get("mentions") or []
    if not isinstance(mentions, list) or len(mentions) > MAX_MENTIONS:
        raise FrameError("invalid-frame", f"Pole `mentions` musi być listą do {MAX_MENTIONS} kont.")
    if data.get("attachment_ids"):
        raise FrameError("unsupported", "Załączniki wysyła się przez REST.")
    reply_to = data.get("reply_to_id")
    return messages.Draft(
        client_msg_id=_uuid_field(data, "client_msg_id"),
        body=body,
        reply_to_id=_uuid_field(data, "reply_to_id") if reply_to else None,
        mentions=[str(item) for item in mentions],
    )


class Dispatcher:
    """Klasa kieruje ramki klienta do obsługi właściwej dla typu."""

    def __init__(self, connection: "Connection") -> None:
        self.connection = connection
        self.runtime = connection.runtime
        self._handlers: dict[str, Callable[[ClientFrame], Awaitable[None]]] = {
            "hello": self._hello,
            "send": self._send,
            "read": self._read,
            "typing": self._typing,
            "ping": self._ping,
            "reauth": self._reauth,
        }

    async def handle(self, frame: ClientFrame) -> None:
        await self._handlers[frame.type](frame)

    def _actor(self, scope: str) -> Actor:
        claims = self.connection.claims
        assert claims is not None
        tokens.require_scope(claims, scope)
        return Actor(sub=claims.sub, request_id=None)

    async def _hello(self, frame: ClientFrame) -> None:
        raise FrameError("unexpected-hello", "Połączenie jest już uwierzytelnione.")

    async def _send(self, frame: ClientFrame) -> None:
        actor = self._actor(auth.WRITE_SCOPE)
        conversation_id = text_field(frame.data, "conversation_id")
        draft = _draft(frame.data)
        async with self.runtime.sessions() as session, session.begin():
            message, created = await messages.send(
                session, self.runtime.outbox, actor, conversation_id, draft
            )
        ack = {"client_msg_id": draft.client_msg_id, "message_id": message.id, "seq": message.seq}
        self.connection.enqueue(protocol.encode("ack", ack, frame.id))
        if created:
            await fanout.conversation_event(
                self.runtime,
                conversation_id,
                "message.sent",
                message.seq,
                fanout.message_payload(message),
            )

    async def _read(self, frame: ClientFrame) -> None:
        actor = self._actor(auth.WRITE_SCOPE)
        conversation_id = text_field(frame.data, "conversation_id")
        seq = int_field(frame.data, "seq")
        announce = await fanout.should_announce_read(self.runtime, actor.sub, conversation_id)
        async with self.runtime.sessions() as session, session.begin():
            cursor = await messages.mark_read(
                session, self.runtime.outbox, actor, conversation_id, seq, announce
            )
        await fanout.receipt(self.runtime, conversation_id, actor.sub, cursor)

    async def _typing(self, frame: ClientFrame) -> None:
        actor = self._actor(auth.WRITE_SCOPE)
        state = text_field(frame.data, "state")
        if state not in protocol.TYPING_STATES:
            raise FrameError("invalid-frame", "Pole `state` przyjmuje `started` albo `stopped`.")
        conversation_id = text_field(frame.data, "conversation_id")
        await fanout.typing(self.runtime, actor.sub, conversation_id, state)

    async def _ping(self, frame: ClientFrame) -> None:
        self.connection.last_ping = time.monotonic()
        await fanout.heartbeat(self.runtime, self.connection.sub, self.connection.id)
        self.connection.enqueue(protocol.encode("pong", {}, frame.id))

    async def _reauth(self, frame: ClientFrame) -> None:
        token = text_field(frame.data, "token")
        try:
            claims = self.runtime.verifier.verify(token)
            tokens.require_scope(claims, auth.READ_SCOPE)
        except ProblemError:
            self.connection.request_close(protocol.CLOSE_UNAUTHORIZED, "nieważny token")
            return
        if claims.sub != self.connection.sub:
            self.connection.request_close(protocol.CLOSE_UNAUTHORIZED, "token innego konta")
            return
        self.connection.claims = claims
        self.connection.checked_at = time.monotonic()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
