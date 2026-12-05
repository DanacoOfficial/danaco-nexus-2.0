# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/unit/test_asgi_middleware.py
# Responsibility:   Implements test_asgi_middleware.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Warstwy ASGI: przepuszczanie ruchu innego niż HTTP i zachowanie przy awarii aplikacji."""

import pytest
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from nexus_chat.http_metrics import HttpMetricsMiddleware
from nexus_chat.metrics import ServiceMetrics, status_class
from nexus_chat.request_context import RequestIdMiddleware, current_request_id


@pytest.mark.parametrize(
    ("status", "expected"),
    [(200, "2xx"), (301, "3xx"), (404, "4xx"), (503, "5xx"), (101, "other")],
)
def test_status_class(status: int, expected: str) -> None:
    assert status_class(status) == expected


async def _receive() -> Message:
    return {"type": "lifespan.startup"}


async def _discard(message: Message) -> None:
    return None


def _recording_app(seen: list[Scope]) -> ASGIApp:
    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        seen.append(scope)

    return app


async def test_non_http_scope_passes_through_both_middlewares() -> None:
    seen: list[Scope] = []
    app = _recording_app(seen)
    metrics = ServiceMetrics("test")
    await HttpMetricsMiddleware(app, metrics)({"type": "lifespan"}, _receive, _discard)
    await RequestIdMiddleware(app)({"type": "lifespan"}, _receive, _discard)
    assert [scope["type"] for scope in seen] == ["lifespan", "lifespan"]


async def test_request_without_response_is_counted_as_server_error() -> None:
    async def failing(scope: Scope, receive: Receive, send: Send) -> None:
        raise RuntimeError("awaria przed odpowiedzią")

    metrics = ServiceMetrics("test")
    with pytest.raises(RuntimeError):
        await HttpMetricsMiddleware(failing, metrics)({"type": "http"}, _receive, _discard)
    sample = metrics.registry.get_sample_value(
        "nexus_chat_http_requests_total", {"environment": "test", "status_class": "5xx"}
    )
    assert sample == 1


async def test_request_id_is_reset_after_request() -> None:
    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": [(b"X-Request-Id", b"stary")]})

    sent: list[Message] = []

    async def collect(message: Message) -> None:
        sent.append(message)

    await RequestIdMiddleware(app)({"type": "http", "headers": []}, _receive, collect)
    values = [v for k, v in sent[0]["headers"] if k.lower() == b"x-request-id"]
    assert len(values) == 1
    assert values[0] != b"stary"
    assert current_request_id() is None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
