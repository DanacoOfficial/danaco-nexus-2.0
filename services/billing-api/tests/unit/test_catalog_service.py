# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_catalog_service.py
# Responsibility:   Implements test_catalog_service.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zgodność cen Stripe z cennikiem, usługa katalogu, kontrola `prices` i trasa `GET /catalog`."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from nexus_api_contracts.problems import ProblemError
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from nexus_billing import app_internal, app_public, metrics
from nexus_billing.catalog.loading import load_pricing
from nexus_billing.catalog.price_check import unverified, verify_prices
from nexus_billing.catalog.service import CatalogService, build_service
from nexus_billing.config import ConfigError, Settings
from nexus_billing.entitlements.catalog import load_tiers
from support import (
    CATALOG_DIRECTORY,
    REPOSITORY_ROOT,
    FakePriceLister,
    http_client,
    matching_stripe_prices,
    settings,
    verifier,
)

PAID = ["standard", "premium", "professional", "business", "ultra"]


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def unused_dependencies() -> tuple[Settings, AsyncEngine]:
    """Kontrola `prices` nie korzysta z bazy; silnik bez połączenia wystarcza do wywołania."""
    url = URL.create("postgresql+asyncpg", database="x")
    return settings(url, None, Path("migrations")), create_async_engine(url)


def make_service(lister: FakePriceLister | None, clock: Clock | None = None) -> CatalogService:
    document, catalog = load_pricing(CATALOG_DIRECTORY)
    return CatalogService(catalog, document, load_tiers(), lister, clock=clock or Clock())


def price(prices: list[dict[str, Any]], key: str) -> dict[str, Any]:
    return next(item for item in prices if item["lookup_key"] == key)


def test_matching_prices_make_every_plan_sellable() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    result = verify_prices(catalog, matching_stripe_prices())
    assert result.ok
    assert all(result.sellable.values())
    assert result.price_ids["premium"] == {
        "month": "price_premium_month",
        "year": "price_premium_year",
    }


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"unit_amount": 9000}, "amount"),
        ({"currency": "eur"}, "currency"),
        ({"recurring": {"interval": "year", "interval_count": 1}}, "interval"),
        ({"recurring": {"interval": "month", "interval_count": 2}}, "interval"),
        ({"tax_behavior": "inclusive"}, "tax_behavior"),
        ({"tax_behavior": "unspecified"}, "tax_behavior"),
    ],
)
def test_price_different_from_price_list_makes_only_that_plan_unsellable(
    change: dict[str, Any], reason: str
) -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    prices = copy.deepcopy(matching_stripe_prices())
    price(prices, "nexus_premium_month").update(change)
    result = verify_prices(catalog, prices)
    assert [(item.plan, item.period, item.reason) for item in result.mismatches] == [
        ("premium", "month", reason)
    ]
    assert result.sellable["premium"] is False
    assert result.sellable["standard"] and result.sellable["free"]
    assert result.price_ids["premium"] == {"year": "price_premium_year"}


def test_missing_and_inactive_prices_are_mismatches() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    prices = [item for item in matching_stripe_prices() if item["lookup_key"] != "nexus_ultra_year"]
    price(prices, "nexus_business_month")["active"] = False
    result = verify_prices(catalog, prices)
    assert {(item.plan, item.period, item.reason) for item in result.mismatches} == {
        ("ultra", "year", "missing"),
        ("business", "month", "missing"),
    }


def test_without_stripe_prices_every_paid_plan_is_unsellable_and_free_is_not_affected() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    result = unverified(catalog)
    assert result.failing_plans() == tuple(sorted(PAID))
    assert result.sellable["free"] is True
    assert not any(result.sellable[code] for code in PAID)


async def test_service_without_price_source_is_unverified() -> None:
    service = make_service(None)
    verification = await service.verification()
    assert not verification.ok
    check = await service.check_prices(*unused_dependencies())
    assert (check.name, check.ok) == ("prices", False)


async def test_service_caches_verification_until_ttl() -> None:
    clock, lister = Clock(), FakePriceLister()
    service = make_service(lister, clock)
    assert (await service.verification()).ok
    clock.now = 299
    await service.verification()
    assert len(lister.calls) == 1
    clock.now = 301
    await service.verification()
    assert len(lister.calls) == 2
    assert sorted(lister.calls[0]) == sorted(
        f"nexus_{code}_{period}" for code in PAID for period in ("month", "year")
    )


async def test_stripe_failure_makes_plans_unsellable_and_is_retried_soon() -> None:
    clock = Clock()
    lister = FakePriceLister(error=ProblemError("service-unavailable", "Stripe nie odpowiada."))
    service = make_service(lister, clock)
    assert not (await service.verification()).ok
    lister.error = None
    clock.now = 10
    assert not (await service.verification()).ok
    clock.now = 31
    assert (await service.verification()).ok


async def test_price_check_reports_failing_plans_without_values() -> None:
    prices = copy.deepcopy(matching_stripe_prices())
    price(prices, "nexus_professional_year")["unit_amount"] = 1
    service = make_service(FakePriceLister(prices))
    check = await service.check_prices(*unused_dependencies())
    assert check.ok is False
    assert check.details == "Ceny Stripe niezgodne z cennikiem: professional."


def public_client(lister: FakePriceLister | None) -> Any:
    config = settings(URL.create("postgresql+asyncpg", database="x"), None, Path("migrations"))
    app = app_public.create_app(config, verifier=verifier(), price_lister=lister)
    return http_client(app)


async def test_catalog_route_is_public_and_shows_prices_without_credits() -> None:
    async with public_client(FakePriceLister()) as http:
        response = await http.get("/api/billing/v1/catalog")
    body = response.json()
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=60"
    assert (body["currency"], body["vat_rate"], body["prices_net"]) == ("PLN", 23, True)
    assert [plan["code"] for plan in body["plans"]] == ["free", "standard", *PAID[1:]]
    premium = next(plan for plan in body["plans"] if plan["code"] == "premium")
    assert (premium["price_month_minor"], premium["price_year_minor"]) == (8900, 97900)
    assert premium["sellable"] is True and premium["featured"] is True
    assert premium["limits"]["storage.bytes"] == 1_073_741_824
    assert body["top_up_amounts_minor"] == [2000, 5000, 10000, 15000, 20000]
    text = response.text.lower()
    assert "credit" not in text and "kredyt" not in text and "internal_unlimited" not in text


async def test_catalog_route_marks_plan_with_wrong_stripe_price_as_unsellable() -> None:
    prices = copy.deepcopy(matching_stripe_prices())
    price(prices, "nexus_standard_month")["unit_amount"] = 999
    async with public_client(FakePriceLister(prices)) as http:
        body = (await http.get("/api/billing/v1/catalog")).json()
    sellable = {plan["code"]: plan["sellable"] for plan in body["plans"]}
    assert sellable == {
        "free": True,
        "standard": False,
        "premium": True,
        "professional": True,
        "business": True,
        "ultra": True,
    }


async def test_catalog_route_without_price_source_has_no_sellable_paid_plan() -> None:
    async with public_client(None) as http:
        body = (await http.get("/api/billing/v1/catalog")).json()
    assert [plan["code"] for plan in body["plans"] if plan["sellable"]] == ["free"]


async def test_catalog_route_needs_no_token_and_is_missing_on_internal_port() -> None:
    config = settings(URL.create("postgresql+asyncpg", database="x"), None, Path("migrations"))
    app = app_internal.create_app(config, verifier=verifier())
    async with http_client(app) as http:
        response = await http.get("/api/billing/v1/catalog")
    assert response.status_code == 404


async def test_metrics_report_price_mismatch_count() -> None:
    prices = copy.deepcopy(matching_stripe_prices())
    price(prices, "nexus_ultra_month")["currency"] = "usd"
    assert await make_service(FakePriceLister(prices)).mismatch_count() == 1
    assert await make_service(FakePriceLister()).mismatch_count() == 0
    report = {"environment": "test", "version": "1", "checks": []}
    assert "nexus_billing_catalog_price_mismatch 1\n" in metrics.render(report, price_mismatches=1)
    assert "price_mismatch" not in metrics.render(report)


def test_openapi_file_matches_the_public_application() -> None:
    config = settings(URL.create("postgresql+asyncpg", database="x"), None, Path("migrations"))
    generated = app_public.create_app(config, verifier=verifier()).openapi()
    published = json.loads(
        (REPOSITORY_ROOT / "contracts" / "schemas" / "billing" / "openapi.json").read_text(encoding="utf-8")
    )
    assert published["paths"] == generated["paths"]
    assert published["components"] == generated["components"]
    assert published["info"]["title"] == generated["info"]["title"]


def test_invalid_catalog_directory_is_a_configuration_error(tmp_path: Path) -> None:
    config = settings(URL.create("postgresql+asyncpg", database="x"), None, Path("migrations"))
    broken = replace(config, catalog_directory=tmp_path)
    with pytest.raises(ConfigError):
        build_service(broken, None)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
