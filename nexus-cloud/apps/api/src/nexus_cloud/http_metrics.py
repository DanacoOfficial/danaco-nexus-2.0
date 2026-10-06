"""Pomiar żądań HTTP: licznik z klasą statusu i histogram czasu obsługi."""

import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from nexus_cloud.metrics import ServiceMetrics

SERVER_ERROR_STATUS = 500


class HttpMetricsMiddleware:
    def __init__(self, app: ASGIApp, metrics: ServiceMetrics):
        self._app = app
        self._metrics = metrics

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        started = time.perf_counter()
        status = SERVER_ERROR_STATUS

        async def capture(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self._app(scope, receive, capture)
        finally:
            self._metrics.observe_request(status, time.perf_counter() - started)
