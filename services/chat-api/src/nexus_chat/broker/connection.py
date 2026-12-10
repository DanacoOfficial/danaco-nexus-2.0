# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/broker/connection.py
# Responsibility:   Implements connection.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Obsługa jednego połączenia WebSocket brokera czatu.

Połączenie przechodzi przez powitanie (`hello` z tokenem w nagłówku albo w ramce), wysyła `ready`
i dalej pracuje w czterech zadaniach: odczyt ramek klienta, wysyłka z kolejki, odbiór skrzynki
z Valkey i pilnowanie `ping` oraz ważności tokenu. Każde zadanie kończy połączenie metodą
`request_close`, a zamknięcie wykonuje wyłącznie metoda `run`.
"""

import asyncio
import contextlib
import logging
import time
from collections import deque
from typing import Any

from fastapi import WebSocket
from nexus_api_contracts import tokens
from nexus_api_contracts.events import uuid7
from nexus_api_contracts.problems import ProblemError
from starlette.websockets import WebSocketDisconnect, WebSocketState
from valkey.exceptions import ValkeyError

from nexus_chat import auth
from nexus_chat.broker import fanout, inbox, protocol
from nexus_chat.broker.dispatch import Dispatcher
from nexus_chat.broker.protocol import ClientFrame, FrameError
from nexus_chat.runtime import Runtime
from nexus_chat.service import moderation

log = logging.getLogger(__name__)

#: Odbiór skrzynki po błędzie Valkey ponawia subskrypcję po tylu sekundach.
PUMP_RETRY_SECONDS = 5.0
#: Zadanie kontrolne połączenia sprawdza `ping` i token co tyle sekund.
WATCH_INTERVAL_SECONDS = 1.0


class Closed(Exception):
    """Wyjątek przerywa powitanie, gdy połączenie zostało już zamknięte."""


class Connection:
    """Klasa prowadzi jedno połączenie klienta od powitania do zamknięcia."""

    def __init__(self, runtime: Runtime, websocket: WebSocket) -> None:
        self.runtime = runtime
        self.websocket = websocket
        self.id = uuid7()
        self.queue: asyncio.Queue[str] = asyncio.Queue(maxsize=protocol.SEND_QUEUE_LIMIT)
        self.claims: tokens.TokenClaims | None = None
        self.cursor = "0-0"
        self.last_ping = time.monotonic()
        self.checked_at = time.monotonic()
        self.close_code = 1000
        self.close_reason = ""
        self.finished = asyncio.Event()
        self._closing = asyncio.Event()
        self._frames: deque[float] = deque()

    @property
    def sub(self) -> str:
        assert self.claims is not None
        return self.claims.sub

    def request_close(self, code: int, reason: str = "") -> None:
        """Metoda zgłasza zamknięcie połączenia; pierwszy zgłoszony kod wygrywa."""
        if not self._closing.is_set():
            self.close_code, self.close_reason = code, reason
            self._closing.set()

    async def close(self, code: int, reason: str) -> None:
        """Metoda zamyka połączenie z zewnątrz (restart procesu) i czeka na koniec obsługi."""
        self.request_close(code, reason)
        await self.finished.wait()

    def enqueue(self, frame: str) -> None:
        """Metoda dodaje ramkę do kolejki wysyłki; przepełnienie zamyka połączenie kodem 1013."""
        try:
            self.queue.put_nowait(frame)
        except asyncio.QueueFull:
            self.request_close(protocol.CLOSE_OVERLOADED, "kolejka wysyłki jest pełna")

    async def run(self) -> None:
        """Metoda obsługuje połączenie od przyjęcia do zamknięcia."""
        await self.websocket.accept()
        if not self.runtime.broker.accepting:
            await self.websocket.close(protocol.CLOSE_RESTART, "restart procesu")
            return
        try:
            hello = await self._handshake()
        except Closed:
            await self._finish_handshake_failure()
            return
        self.runtime.broker.add(self)
        try:
            await self._serve(hello)
        finally:
            self.runtime.broker.discard(self)
            await fanout.disconnected(self.runtime, self.sub, self.id)
            self.finished.set()

    async def _finish_handshake_failure(self) -> None:
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await self.websocket.close(self.close_code, self.close_reason)
        self.finished.set()

    async def _receive_text(self) -> str:
        message = await self.websocket.receive()
        if message["type"] == "websocket.disconnect":
            raise WebSocketDisconnect(message.get("code", 1000))
        text = message.get("text")
        if text is None:
            text = (message.get("bytes") or b"").decode("utf-8", errors="replace")
        if len(text.encode("utf-8")) > protocol.MAX_CLIENT_FRAME_BYTES:
            self.request_close(protocol.CLOSE_FRAME_TOO_LARGE, "ramka jest za duża")
            raise Closed
        return text

    def _verify(self, token: str | None) -> tokens.TokenClaims:
        claims = self.runtime.verifier.verify(token or "")
        tokens.require_scope(claims, auth.READ_SCOPE)
        return claims

    async def _handshake(self) -> ClientFrame:
        try:
            text = await asyncio.wait_for(self._receive_text(), protocol.HELLO_TIMEOUT_SECONDS)
            frame = protocol.decode(text)
        except (TimeoutError, FrameError, WebSocketDisconnect) as error:
            self.request_close(protocol.CLOSE_UNAUTHORIZED, "brak poprawnej ramki hello")
            raise Closed from error
        if frame.type != "hello":
            self.request_close(protocol.CLOSE_UNAUTHORIZED, "pierwsza ramka musi być hello")
            raise Closed
        header = self.websocket.headers.get("authorization")
        try:
            token = tokens.bearer_token(header) if header else frame.data.get("token")
            self.claims = self._verify(token if isinstance(token, str) else None)
        except ProblemError as error:
            self.request_close(protocol.CLOSE_UNAUTHORIZED, "brak ważnego tokenu")
            raise Closed from error
        async with self.runtime.sessions() as session:
            sanction = await moderation.sanction(session, self.claims.sub)
        if sanction == "suspend":
            self.request_close(protocol.CLOSE_FORBIDDEN, "konto zawieszone w czacie")
            raise Closed
        return frame

    async def _resume(self, hello: ClientFrame) -> tuple[bool, str | None]:
        """Metoda ustala kursor skrzynki; zwraca flagę wznowienia i powód `resync_required`."""
        resume_from = hello.data.get("resume_from")
        try:
            if isinstance(resume_from, str) and resume_from:
                state = await inbox.resume_state(self.runtime.cache, self.sub, resume_from)
                if state == "resumed":
                    self.cursor = resume_from
                    return True, None
                self.cursor = await inbox.latest_id(self.runtime.cache, self.sub)
                return False, state
            self.cursor = await inbox.latest_id(self.runtime.cache, self.sub)
        except ValkeyError:
            return False, "stream_lost"
        return False, None

    async def _serve(self, hello: ClientFrame) -> None:
        resumed, resync = await self._resume(hello)
        ready = {
            "connection_id": self.id,
            "session_resumed": resumed,
            "heartbeat_s": protocol.HEARTBEAT_SECONDS,
        }
        self.enqueue(protocol.encode("ready", ready, hello.id))
        if resync is not None:
            self.enqueue(protocol.encode("resync_required", {"reason": resync}))
        await fanout.connected(self.runtime, self.sub, self.id)
        workers = [
            asyncio.create_task(self._read_loop()),
            asyncio.create_task(self._pump_loop()),
            asyncio.create_task(self._watch_loop()),
        ]
        writer = asyncio.create_task(self._write_loop())
        await self._closing.wait()
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        await self._drain(writer)

    async def _drain(self, writer: asyncio.Task[None]) -> None:
        """Metoda pozwala wysłać ramki z kolejki (najwyżej 5 s) i zamyka gniazdo kodem
        zgłoszonym w `request_close`."""
        if self.close_code in (protocol.CLOSE_RESTART, 1000):
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self.queue.join(), timeout=5.0)
        writer.cancel()
        await asyncio.gather(writer, return_exceptions=True)
        if self.websocket.application_state != WebSocketState.DISCONNECTED:
            with contextlib.suppress(RuntimeError, WebSocketDisconnect):
                await self.websocket.close(self.close_code, self.close_reason)

    async def _write_loop(self) -> None:
        try:
            while True:
                frame = await self.queue.get()
                try:
                    await self.websocket.send_text(frame)
                finally:
                    self.queue.task_done()
        except (WebSocketDisconnect, RuntimeError):
            self.request_close(1000, "klient rozłączył się")

    def _within_rate(self) -> bool:
        now = time.monotonic()
        while self._frames and now - self._frames[0] > protocol.FRAME_WINDOW_SECONDS:
            self._frames.popleft()
        self._frames.append(now)
        return len(self._frames) <= protocol.FRAME_LIMIT

    async def _read_loop(self) -> None:
        dispatcher = Dispatcher(self)
        try:
            while True:
                text = await self._receive_text()
                if not self._within_rate():
                    self.request_close(protocol.CLOSE_RATE_LIMITED, "za dużo ramek")
                    return
                await self._handle(dispatcher, text)
        except (WebSocketDisconnect, Closed):
            self.request_close(1000, "klient rozłączył się")

    async def _handle(self, dispatcher: Dispatcher, text: str) -> None:
        frame_id: str | None = None
        try:
            frame = protocol.decode(text)
            frame_id = frame.id
            await dispatcher.handle(frame)
        except FrameError as error:
            self.enqueue(
                protocol.encode("error", {"code": error.code, "detail": error.detail}, frame_id)
            )
        except ProblemError as error:
            self.enqueue(protocol.encode("error", _problem(error), frame_id))

    async def _pump_loop(self) -> None:
        while True:
            try:
                await self._pump()
            except ValkeyError:
                log.warning("odbiór skrzynki połączenia przerwany błędem Valkey")
                self.enqueue(protocol.encode("resync_required", {"reason": "stream_lost"}))
                await asyncio.sleep(PUMP_RETRY_SECONDS)

    async def _pump(self) -> None:
        pubsub = self.runtime.cache.pubsub()
        try:
            await pubsub.subscribe(inbox.wake_channel(self.sub))
            await self._deliver_backlog()
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message is None:
                    continue
                data = message.get("data")
                if data == inbox.WAKE:
                    await self._deliver_backlog()
                elif isinstance(data, str):
                    self.enqueue(data)
        finally:
            with contextlib.suppress(ValkeyError):
                await pubsub.aclose()  # type: ignore[no-untyped-call]

    async def _deliver_backlog(self) -> None:
        while True:
            entries = await inbox.read_after(self.runtime.cache, self.sub, self.cursor)
            for stream_id, event in entries:
                self.enqueue(protocol.encode("event", {"stream_id": stream_id, **event}))
                self.cursor = stream_id
            if len(entries) < inbox.READ_BATCH:
                return

    async def _watch_loop(self) -> None:
        while True:
            await asyncio.sleep(WATCH_INTERVAL_SECONDS)
            now = time.monotonic()
            if now - self.last_ping > protocol.PING_TIMEOUT_SECONDS:
                self.request_close(protocol.CLOSE_PING_TIMEOUT, "brak ping")
                return
            if now - self.checked_at >= protocol.REVALIDATE_SECONDS:
                self.checked_at = now
                if _expired(self.claims):
                    self.request_close(protocol.CLOSE_UNAUTHORIZED, "token wygasł")
                    return


def _expired(claims: tokens.TokenClaims | None) -> bool:
    expires = claims.raw.get("exp") if claims is not None else None
    return not isinstance(expires, int | float) or expires <= time.time()


def _problem(error: ProblemError) -> dict[str, Any]:
    return {"code": error.code, "detail": error.detail, **error.extensions}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
