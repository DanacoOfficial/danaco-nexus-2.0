# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/stripe/http.py
# Responsibility:   Implements http.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wywołania REST Stripe: uwierzytelnienie, idempotencja, ponawianie, mapowanie błędów, metryki."""

from __future__ import annotations

import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable, Mapping
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote, urlencode

import httpx
from nexus_api_contracts.problems import ProblemError

from nexus_billing.stripe import metrics
from nexus_billing.stripe.form import encode_form
from nexus_billing.stripe.settings import StripeSettings

logger = logging.getLogger("nexus_billing.stripe")

CONNECT_TIMEOUT_S = 5.0
RETRY_DELAYS_S = (0.5, 2.0, 8.0)
MAX_RETRY_AFTER_S = 30.0
RESPONSE_TIME_KEY = "_stripe_response_time"
DEPENDENCY = "stripe"
UNAVAILABLE_DETAIL = "System płatności jest chwilowo niedostępny. Spróbuj za chwilę."
REJECTED_DETAIL = "System płatności odrzucił zlecenie. Sprawdź dane i spróbuj ponownie."
MUTATING_METHODS = ("POST", "DELETE")


def _unavailable(retry_after: int | None = None) -> ProblemError:
    extensions: dict[str, Any] = {"dependency": DEPENDENCY}
    if retry_after is not None:
        extensions["retry_after_seconds"] = retry_after
    return ProblemError("service-unavailable", UNAVAILABLE_DETAIL, **extensions)


def _retry_after(response: httpx.Response) -> float | None:
    raw = response.headers.get("retry-after", "")
    if not raw.isdigit():
        return None
    return min(float(raw), MAX_RETRY_AFTER_S)


class StripeHttp:
    """Wysyła żądania do API Stripe; każde `POST` i `DELETE` wymaga `Idempotency-Key`."""

    def __init__(
        self,
        settings: StripeSettings,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.api_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {settings.secret_key}",
                "Stripe-Version": settings.api_version,
            },
            timeout=httpx.Timeout(settings.timeout_s, connect=CONNECT_TIMEOUT_S),
            transport=transport,
        )
        self._sleep = sleep
        self._jitter = jitter

    async def request(
        self,
        method: str,
        template: str,
        data: Mapping[str, Any] | None = None,
        *,
        idempotency_key: str = "",
        with_time: bool = False,
        path: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """Zwraca odpowiedź Stripe; `with_time` dopisuje `RESPONSE_TIME_KEY` (zegar Stripe)."""
        if method in MUTATING_METHODS and not idempotency_key:
            raise ValueError(f"{method} {template} wymaga klucza idempotencji.")
        quoted = {name: quote(value, safe="") for name, value in (path or {}).items()}
        url_path = template.format(**quoted)
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        pairs = encode_form(data) if data else []
        attempt = 0
        while True:
            response = await self._attempt(method, url_path, template, pairs, headers)
            delay = self._retry_delay(response, attempt)
            if delay is None:
                return self._result(response, method, template, with_time)
            await self._sleep(delay)
            attempt += 1

    async def _attempt(
        self,
        method: str,
        path: str,
        template: str,
        pairs: list[tuple[str, str]],
        headers: Mapping[str, str],
    ) -> httpx.Response | None:
        started = time.monotonic()
        try:
            if method == "GET":
                response = await self._client.get(path, params=urlencode(pairs), headers=headers)
            else:
                # Klucze z encode_form są unikalne, a httpx koduje formularz tylko ze słownika.
                response = await self._client.request(
                    method, path, data=dict(pairs) if pairs else None, headers=headers
                )
        except httpx.HTTPError as error:
            metrics.record(method, template, "network_error", time.monotonic() - started)
            logger.warning("Brak połączenia ze Stripe (%s %s): %r", method, template, error)
            return None
        metrics.record(method, template, str(response.status_code), time.monotonic() - started)
        return response

    def _retry_delay(self, response: httpx.Response | None, attempt: int) -> float | None:
        """Przerwa przed kolejną próbą albo `None`, gdy wynik jest ostateczny."""
        if attempt >= len(RETRY_DELAYS_S):
            return None
        if response is None:
            return self._backoff(attempt, None)
        flag = response.headers.get("stripe-should-retry", "").lower()
        status = response.status_code
        if flag == "false":
            return None
        retryable = status == 429 or status >= 500 or (status == 409 and flag == "true")
        return self._backoff(attempt, _retry_after(response)) if retryable else None

    def _backoff(self, attempt: int, retry_after: float | None) -> float:
        if retry_after is not None:
            return retry_after
        return RETRY_DELAYS_S[attempt] * (0.75 + 0.5 * self._jitter())

    def _result(
        self, response: httpx.Response | None, method: str, template: str, with_time: bool
    ) -> dict[str, Any]:
        if response is None:
            raise _unavailable()
        try:
            body = response.json()
        except ValueError:
            logger.warning(
                "Stripe %s %s → %s: odpowiedź nie jest JSON-em",
                method,
                template,
                response.status_code,
            )
            raise _unavailable() from None
        if response.status_code >= 400:
            raise self._error(response, body, method, template)
        if not isinstance(body, dict):
            raise _unavailable()
        result = dict(body)
        if with_time:
            try:
                result[RESPONSE_TIME_KEY] = int(
                    parsedate_to_datetime(response.headers["date"]).timestamp()
                )
            except (KeyError, TypeError, ValueError):
                pass
        return result

    @staticmethod
    def _error(response: httpx.Response, body: Any, method: str, template: str) -> ProblemError:
        details = body.get("error", {}) if isinstance(body, dict) else {}
        message = str(details.get("message", ""))
        logger.warning(
            "Stripe %s %s → %s (stripe_request_id=%s, type=%s): %s",
            method,
            template,
            response.status_code,
            response.headers.get("request-id", ""),
            details.get("type", ""),
            message,
        )
        if response.status_code == 429 or response.status_code >= 500:
            retry_after = _retry_after(response)
            return _unavailable(None if retry_after is None else int(retry_after))
        if details.get("type") == "card_error" and message:
            item = {"pointer": "/payment", "detail": message, "code": "card_error"}
            return ProblemError("validation-failed", message, errors=[item])
        return ProblemError("service-unavailable", REJECTED_DETAIL, dependency=DEPENDENCY)

    async def close(self) -> None:
        await self._client.aclose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
