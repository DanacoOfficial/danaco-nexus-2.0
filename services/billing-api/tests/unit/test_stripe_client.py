# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_stripe_client.py
# Responsibility:   Implements test_stripe_client.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klient Stripe na `httpx.MockTransport`: formularz, nagłówki, ponawianie, mapowanie błędów."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import parse_qsl

import httpx
import pytest
from nexus_api_contracts.problems import ProblemError

from nexus_billing.stripe import metrics
from nexus_billing.stripe.client import HttpStripeClient
from nexus_billing.stripe.http import RESPONSE_TIME_KEY, RETRY_DELAYS_S, StripeHttp
from nexus_billing.stripe.settings import StripeSettings

KEY = "rk_test_" + "a" * 24
Handler = Callable[[httpx.Request], httpx.Response]


class Recorder:
    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []
        self.sleeps: list[float] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)

    def client(self) -> HttpStripeClient:
        settings = StripeSettings("2025-09-30.clover", KEY, ())
        http = StripeHttp(
            settings, httpx.MockTransport(self.handle), sleep=self.sleep, jitter=lambda: 0.5
        )
        return HttpStripeClient(settings, http=http)


def ok(
    body: Mapping[str, Any] | None = None, headers: Mapping[str, str] | None = None
) -> httpx.Response:
    return httpx.Response(200, json=body or {"id": "x"}, headers=headers)


def error(
    status: int, body: Mapping[str, Any] | None = None, headers: Mapping[str, str] | None = None
) -> httpx.Response:
    return httpx.Response(status, json=body or {"error": {"message": "szczegóły"}}, headers=headers)


def form(request: httpx.Request) -> dict[str, str]:
    return dict(parse_qsl(request.content.decode()))


@pytest.fixture(autouse=True)
def clean_metrics() -> None:
    metrics.reset()


async def test_request_carries_auth_version_and_encoded_form() -> None:
    recorder = Recorder(ok({"id": "cs_1"}))
    session = await recorder.client().create_checkout_session(
        {"mode": "subscription", "line_items": [{"price": "price_1", "quantity": 1}]},
        idempotency_key="nexus-billing:checkout:k1",
    )
    request = recorder.requests[0]
    assert session["id"] == "cs_1"
    assert (request.method, request.url.path) == ("POST", "/v1/checkout/sessions")
    assert request.headers["authorization"] == f"Bearer {KEY}"
    assert request.headers["stripe-version"] == "2025-09-30.clover"
    assert request.headers["idempotency-key"] == "nexus-billing:checkout:k1"
    assert request.headers["content-type"] == "application/x-www-form-urlencoded"
    assert form(request) == {
        "mode": "subscription",
        "line_items[0][price]": "price_1",
        "line_items[0][quantity]": "1",
    }


async def test_get_sends_query_without_idempotency_key() -> None:
    recorder = Recorder(ok({"data": [{"id": "sub_1"}]}))
    result = await recorder.client().list_subscriptions(1_700_000_000)
    request = recorder.requests[0]
    assert result == [{"id": "sub_1"}]
    assert "idempotency-key" not in request.headers
    assert dict(request.url.params) == {
        "status": "all",
        "created[gte]": "1700000000",
        "limit": "100",
    }


async def test_list_prices_asks_for_active_prices_by_lookup_keys() -> None:
    recorder = Recorder(ok({"data": [{"id": "price_1", "lookup_key": "nexus_premium_month"}]}))
    result = await recorder.client().list_prices(["nexus_premium_month", "nexus_premium_year"])
    request = recorder.requests[0]
    assert result == [{"id": "price_1", "lookup_key": "nexus_premium_month"}]
    assert (request.method, request.url.path) == ("GET", "/v1/prices")
    assert "idempotency-key" not in request.headers
    assert dict(request.url.params) == {
        "lookup_keys[0]": "nexus_premium_month",
        "lookup_keys[1]": "nexus_premium_year",
        "active": "true",
        "limit": "100",
    }


async def test_cancel_subscription_sends_delete_with_flags() -> None:
    recorder = Recorder(ok({"status": "canceled"}))
    await recorder.client().cancel_subscription(
        "sub_1", prorate=False, invoice_now=True, idempotency_key="nexus-billing:cancel:d1"
    )
    request = recorder.requests[0]
    assert (request.method, request.url.path) == ("DELETE", "/v1/subscriptions/sub_1")
    assert form(request) == {"prorate": "false", "invoice_now": "true"}
    assert request.headers["idempotency-key"] == "nexus-billing:cancel:d1"


async def test_identifier_is_quoted_in_path() -> None:
    recorder = Recorder(ok())
    await recorder.client().get_customer("cus/../x")
    assert recorder.requests[0].url.raw_path == b"/v1/customers/cus%2F..%2Fx"


async def test_mutating_call_without_idempotency_key_is_a_programming_error() -> None:
    recorder = Recorder(ok())
    with pytest.raises(ValueError, match="klucza idempotencji"):
        await recorder.client().delete_customer("cus_1", idempotency_key="")
    assert recorder.requests == []


async def test_subscription_response_carries_stripe_clock() -> None:
    recorder = Recorder(ok({"id": "sub_1"}, {"date": "Wed, 21 Oct 2026 07:28:00 GMT"}))
    subscription = await recorder.client().get_subscription("sub_1")
    assert subscription[RESPONSE_TIME_KEY] == 1792567680


async def test_card_error_gives_stripe_text_as_validation_problem() -> None:
    body = {"error": {"type": "card_error", "message": "Karta została odrzucona."}}
    recorder = Recorder(error(402, body))
    with pytest.raises(ProblemError) as caught:
        await recorder.client().create_customer("a@b.pl", "", {}, idempotency_key="k")
    assert caught.value.code == "validation-failed"
    assert caught.value.detail == "Karta została odrzucona."
    assert len(recorder.requests) == 1


async def test_other_client_error_hides_stripe_text() -> None:
    body = {"error": {"type": "invalid_request_error", "message": "No such price: 'price_x'"}}
    recorder = Recorder(error(400, body))
    with pytest.raises(ProblemError) as caught:
        await recorder.client().get_price("price_x")
    assert caught.value.code == "service-unavailable"
    assert caught.value.extensions == {"dependency": "stripe"}
    assert "price_x" not in caught.value.detail


async def test_non_json_response_is_service_unavailable() -> None:
    recorder = Recorder(httpx.Response(200, text="<html>"))
    with pytest.raises(ProblemError) as caught:
        await recorder.client().get_price("price_1")
    assert caught.value.code == "service-unavailable"


@pytest.mark.parametrize("status", [429, 503])
async def test_retriable_status_is_retried_three_times_with_same_key(status: int) -> None:
    recorder = Recorder(error(status))
    with pytest.raises(ProblemError) as caught:
        await recorder.client().create_customer(
            "a@b.pl", "", {}, idempotency_key="nexus-billing:c:1"
        )
    assert caught.value.code == "service-unavailable"
    assert len(recorder.requests) == 4
    assert {r.headers["idempotency-key"] for r in recorder.requests} == {"nexus-billing:c:1"}
    assert recorder.sleeps == list(RETRY_DELAYS_S)


async def test_retry_succeeds_after_transient_failure() -> None:
    recorder = Recorder(error(503), ok({"id": "cus_1"}))
    customer = await recorder.client().create_customer("a@b.pl", "", {}, idempotency_key="k")
    assert customer["id"] == "cus_1"
    assert len(recorder.requests) == 2


async def test_should_retry_false_stops_retrying() -> None:
    recorder = Recorder(error(503, headers={"stripe-should-retry": "false"}))
    with pytest.raises(ProblemError):
        await recorder.client().get_price("price_1")
    assert len(recorder.requests) == 1


async def test_retry_after_header_has_priority() -> None:
    recorder = Recorder(error(429, headers={"retry-after": "7"}), ok())
    await recorder.client().get_price("price_1")
    assert recorder.sleeps == [7.0]


async def test_idempotency_conflict_is_retried_only_when_stripe_allows() -> None:
    conflict = {"error": {"type": "idempotency_error", "message": "w toku"}}
    allowed = Recorder(error(409, conflict, headers={"stripe-should-retry": "true"}), ok())
    await allowed.client().create_customer("", "", {}, idempotency_key="k")
    assert len(allowed.requests) == 2
    refused = Recorder(error(409, conflict))
    with pytest.raises(ProblemError):
        await refused.client().create_customer("", "", {}, idempotency_key="k")
    assert len(refused.requests) == 1


async def test_network_error_is_retried_then_reported() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("odmowa", request=request)

    settings = StripeSettings("2025-09-30.clover", KEY, ())
    sleeps: list[float] = []

    async def sleep(seconds: float) -> None:
        sleeps.append(seconds)

    http = StripeHttp(settings, httpx.MockTransport(handler), sleep=sleep)
    with pytest.raises(ProblemError) as caught:
        await HttpStripeClient(settings, http=http).get_price("price_1")
    assert caught.value.code == "service-unavailable"
    assert calls == 4 and len(sleeps) == 3


async def test_promotion_code_gets_coupon_fetched_separately() -> None:
    code = {"data": [{"id": "promo_1", "promotion": {"type": "coupon", "coupon": "cpn_1"}}]}
    recorder = Recorder(ok(code), ok({"id": "cpn_1", "percent_off": 10}))
    found = await recorder.client().find_promotion_code("LATO")
    assert found is not None
    assert found["promotion"]["coupon"]["percent_off"] == 10
    assert dict(recorder.requests[0].url.params) == {"code": "LATO", "active": "true", "limit": "1"}


async def test_promotion_code_not_found_gives_none() -> None:
    assert await Recorder(ok({"data": []})).client().find_promotion_code("BRAK") is None


async def test_list_events_filters_by_time_and_types() -> None:
    recorder = Recorder(ok({"data": [{"id": "evt_1"}]}))
    events = await recorder.client().list_events(10, types=["invoice.paid", "charge.refunded"])
    params = dict(recorder.requests[0].url.params)
    assert events == [{"id": "evt_1"}]
    assert params["created[gte]"] == "10"
    assert params["types[0]"] == "invoice.paid" and params["types[1]"] == "charge.refunded"


async def test_metrics_count_requests_by_template_and_status() -> None:
    recorder = Recorder(error(503), ok())
    await recorder.client().get_customer("cus_1")
    text = metrics.render()
    assert (
        'nexus_billing_stripe_requests_total{method="GET",path_template="/customers/{id}",status="503"} 1'
        in text
    )
    assert (
        'nexus_billing_stripe_requests_total{method="GET",path_template="/customers/{id}",status="200"} 1'
        in text
    )
    assert "nexus_billing_stripe_request_duration_seconds_count" in text
    assert "cus_1" not in text


async def test_update_customer_sends_metadata_as_nested_form_fields() -> None:
    recorder = Recorder(ok({"id": "cus_1"}))
    await recorder.client().update_customer(
        "cus_1", metadata={"nexus_sub": "s-1"}, idempotency_key="nexus-migracja-cus_1"
    )
    request = recorder.requests[0]
    assert request.url.path == "/v1/customers/cus_1"
    assert form(request) == {"metadata[nexus_sub]": "s-1"}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
