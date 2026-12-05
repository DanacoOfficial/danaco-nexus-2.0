# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/request_context.py
# Responsibility:   Implements request_context.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`X-Request-Id`: nadanie, zwrot w odpowiedzi i dostęp z kodu usługi.

Zgodnie z rozdziałem „`X-Request-Id`” konwencji API w overview.md.
"""

from contextvars import ContextVar

from nexus_api_contracts import request_id
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_current: ContextVar[str | None] = ContextVar("request_id", default=None)


def current_request_id() -> str | None:
    """Funkcja zwraca identyfikator bieżącego żądania; poza żądaniem (zadania w tle) zwraca
    `None`."""
    return _current.get()


class RequestIdMiddleware:
    """Czysty ASGI, żeby nagłówek trafiał także do odpowiedzi budowanych poza stosem tras."""

    def __init__(self, app: ASGIApp):
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        identifier = request_id.resolve_request_id(headers)
        scope.setdefault("state", {})["request_id"] = identifier
        token = _current.set(identifier)

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                response_headers = [
                    (k, v) for k, v in message["headers"] if k.lower() != b"x-request-id"
                ]
                response_headers.append((request_id.HEADER.lower().encode(), identifier.encode()))
                message = {**message, "headers": response_headers}
            await send(message)

        try:
            await self._app(scope, receive, send_with_header)
        finally:
            _current.reset(token)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
