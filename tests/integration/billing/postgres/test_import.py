# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_import.py
# Responsibility:   Implements test_import.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy importu danych Nexus AI na danych syntetycznych odwzorowujących inwentarz migracji."""

import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl

import httpx
import pytest
import pytest_asyncio
from nexus_billing import app_internal
from nexus_billing.entitlements.catalog.sync import synchronize_catalog
from nexus_billing.migration_import.summary import history_digest
from nexus_billing.stripe.client import HttpStripeClient
from nexus_billing.stripe.http import StripeHttp
from nexus_billing.stripe.settings import StripeSettings
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine
from support import bearer, settings, verifier

pytestmark = pytest.mark.postgres

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "import"
PREFIX = "/api/billing/v1/internal/import"
OWNER = "00000000-0000-0000-0000-0000000000a1"
MIGRATION_CLIENT = {
    "scope": "nexus.billing.internal",
    "client_id": "nexus-platform-migrations-service",
}


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest_asyncio.fixture
async def seeded(engine: AsyncEngine) -> AsyncEngine:
    await synchronize_catalog(engine)
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO account_projection (account_sub, kind, status, email_verified)"
                " VALUES (:account_sub, :kind, :status, :email_verified)"
            ),
            fixture("accounts"),
        )
    return engine


@pytest_asyncio.fixture
async def http(
    seeded: AsyncEngine, database_url: URL, tmp_path: Path, migrations_directory: Path
) -> AsyncIterator[httpx.AsyncClient]:
    config = settings(database_url, tmp_path, migrations_directory)
    app = app_internal.create_app(config, engine=seeded, verifier=verifier())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://billing", headers=bearer(**MIGRATION_CLIENT)
    ) as client:
        yield client


async def post(
    http: httpx.AsyncClient, route: str, items: list[Any], **fields: Any
) -> dict[str, Any]:
    response = await http.post(f"{PREFIX}/{route}", json={"items": items, **fields})
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


async def import_everything(http: httpx.AsyncClient) -> None:
    await post(http, "subscriptions", fixture("subscriptions"))
    await post(http, "credit-opening-balances", fixture("opening_balances"))
    await post(http, "credit-ledger-history", fixture("ledger_history"))


async def scalar(engine: AsyncEngine, query: str) -> Any:
    async with engine.connect() as connection:
        return (await connection.execute(text(query))).scalar_one()


async def snapshot(engine: AsyncEngine) -> dict[str, list[Any]]:
    tables = ("stripe_customers", "subscriptions", "credit_balances", "credit_ledger",
              "credit_ledger_history", "import_skipped_records")  # fmt: skip
    result: dict[str, list[Any]] = {}
    async with engine.connect() as connection:
        for table in tables:
            rows = await connection.execute(text(f"SELECT * FROM {table} ORDER BY 1, 2"))
            result[table] = [tuple(row) for row in rows]
    return result


async def test_orphans_are_skipped_and_reported_in_summary(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    subscriptions = await post(http, "subscriptions", fixture("subscriptions"))
    balances = await post(http, "credit-opening-balances", fixture("opening_balances"))
    history = await post(http, "credit-ledger-history", fixture("ledger_history"))
    assert subscriptions["accepted"] == 1
    assert {item["reason"] for item in subscriptions["skipped"]} == {"orphaned", "none"}
    assert (balances["accepted"], len(balances["skipped"])) == (3, 78)
    assert (history["accepted"], len(history["skipped"])) == (50, 78)
    assert not (subscriptions["errors"] or balances["errors"] or history["errors"])
    summary = (await http.get(f"{PREFIX}/summary")).json()
    assert summary["skipped"]["subscriptions"]["orphaned"]["records"] == 21
    assert summary["skipped"]["subscriptions"]["none"]["records"] == 1
    assert summary["skipped"]["credit-opening-balances"]["orphaned"] == {
        "records": 78, "amount": 42_698,
    }  # fmt: skip
    assert summary["skipped"]["credit-ledger-history"]["orphaned"]["records"] == 78


async def test_owner_subscription_is_stored_as_operator_plan(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    await post(http, "subscriptions", fixture("subscriptions"))
    async with seeded.connect() as connection:
        rows = (
            await connection.execute(
                text(
                    "SELECT account_sub::text, source, plan_code, status, stripe_subscription_id FROM subscriptions"
                )
            )
        ).all()
        legacy = (
            await connection.execute(
                text("SELECT legacy_reference FROM stripe_customers WHERE account_sub = :sub"),
                {"sub": OWNER},
            )
        ).scalar_one()
    assert [tuple(row) for row in rows] == [
        (OWNER, "operator", "internal_unlimited", "active", None)
    ]
    assert legacy == "ADMIN_OWNER"


async def test_opening_balances_equal_sum_of_existing_account_balances(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    await import_everything(http)
    expected = sum(
        item["balance"] for item in fixture("opening_balances")
        if item["billing_account_sub"] in {a["account_sub"] for a in fixture("accounts")}
    )  # fmt: skip
    assert expected == 1_052_651 + 59_638
    assert await scalar(seeded, "SELECT sum(balance) FROM credit_balances") == expected
    assert (
        await scalar(
            seeded, "SELECT sum(delta) FROM credit_ledger WHERE reason = 'opening_balance'"
        )
        == expected
    )
    assert (
        await scalar(seeded, "SELECT count(*) FROM credit_ledger WHERE ref_type = 'migration'") == 3
    )
    summary = (await http.get(f"{PREFIX}/summary")).json()
    assert summary["credit_balances"]["unbalanced_accounts"] == 0


async def test_history_matches_movements_of_existing_accounts_one_to_one(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    await import_everything(http)
    existing = {a["account_sub"] for a in fixture("accounts")}
    movements = [m for m in fixture("ledger_history") if m["billing_account_sub"] in existing]
    assert len(movements) == 50
    assert await scalar(seeded, "SELECT count(*) FROM credit_ledger_history") == len(movements)
    summary = (await http.get(f"{PREFIX}/summary")).json()["ledger_history"]
    assert summary["rows"] == len(movements)
    assert summary["delta_sum"] == sum(m["delta"] for m in movements)
    assert summary["sha256"] == history_digest([(m["source_id"], m["delta"]) for m in movements])
    stored = await scalar(
        seeded,
        "SELECT count(*) FROM credit_ledger_history WHERE source = 'nexus-ai' AND ref_id IS NOT NULL",
    )
    assert stored == 47


async def test_second_import_with_same_batches_changes_nothing(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    await import_everything(http)
    before = await snapshot(seeded)
    summary_before = (await http.get(f"{PREFIX}/summary")).json()
    await import_everything(http)
    assert await snapshot(seeded) == before
    assert (await http.get(f"{PREFIX}/summary")).json() == summary_before


async def test_dry_run_reports_result_but_writes_nothing(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    result = await post(http, "credit-opening-balances", fixture("opening_balances"), dry_run=True)
    assert (result["accepted"], len(result["skipped"]), result["dry_run"]) == (3, 78, True)
    assert await scalar(seeded, "SELECT count(*) FROM credit_balances") == 0
    assert await scalar(seeded, "SELECT count(*) FROM import_skipped_records") == 0


async def test_inconsistent_source_ledger_is_rejected(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    broken = {**fixture("opening_balances")[0], "source_balance_after_last": 1}
    result = await post(http, "credit-opening-balances", [broken])
    assert result["errors"] == [
        {"source_id": broken["billing_account_sub"], "reason": "ledger_inconsistent"}
    ]
    assert await scalar(seeded, "SELECT count(*) FROM credit_balances") == 0


async def test_different_balance_for_imported_account_is_rejected(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    first = fixture("opening_balances")[0]
    await post(http, "credit-opening-balances", [first])
    changed = {
        **first,
        "balance": first["balance"] + 5,
        "source_balance_after_last": first["balance"] + 5,
    }
    result = await post(http, "credit-opening-balances", [changed])
    assert [error["reason"] for error in result["errors"]] == ["balance_exists_different"]
    assert await scalar(seeded, "SELECT sum(balance) FROM credit_balances") == first["balance"]


async def test_app_role_cannot_update_history(http: httpx.AsyncClient, seeded: AsyncEngine) -> None:
    await import_everything(http)
    with pytest.raises(ProgrammingError, match="permission denied"):
        async with seeded.begin() as connection:
            await connection.execute(text("UPDATE credit_ledger_history SET delta = 0"))
    with pytest.raises(ProgrammingError, match="permission denied"):
        async with seeded.begin() as connection:
            await connection.execute(text("DELETE FROM credit_ledger"))


async def test_conflicting_stripe_customer_is_reported_per_record(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    accounts = [a["account_sub"] for a in fixture("accounts")]
    paid = {
        **fixture("subscriptions")[0], "status": "active", "stripe_customer_id": "cus_shared",
        "stripe_subscription_id": "sub_a", "period": "month",
    }  # fmt: skip
    first = {**paid, "account_sub": accounts[0]}
    second = {**paid, "account_sub": accounts[1], "stripe_subscription_id": "sub_b"}
    result = await post(http, "subscriptions", [first, second])
    assert result["accepted"] == 1
    assert result["errors"] == [{"source_id": accounts[1], "reason": "stripe_customer_conflict"}]


async def test_stripe_events_and_funnel_are_imported_idempotently(
    http: httpx.AsyncClient, seeded: AsyncEngine
) -> None:
    for _ in range(2):
        events = await post(http, "stripe-events", fixture("stripe_events"))
        funnel = await http.post(f"{PREFIX}/funnel", json=fixture("funnel"))
        assert events["accepted"] == 1
        assert funnel.json()["accepted"] == 3
    assert await scalar(seeded, "SELECT count(*) FROM stripe_events WHERE source = 'import'") == 1
    assert await scalar(seeded, "SELECT count(*) FROM funnel_test_accounts") == 3


async def test_import_requires_migration_client(http: httpx.AsyncClient) -> None:
    other = bearer(scope="nexus.billing.internal", client_id="nexus-chat-service")
    response = await http.post(f"{PREFIX}/subscriptions", json={"items": []}, headers=other)
    assert response.status_code == 403
    assert response.json()["reason"] == "client_not_allowed"


async def test_batch_over_limit_is_rejected(http: httpx.AsyncClient) -> None:
    response = await http.post(f"{PREFIX}/stripe-events", json={"items": [{}] * 501})
    assert response.status_code == 422


def metadata_client(requests: list[httpx.Request]) -> HttpStripeClient:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id": "x"})

    stripe_settings = StripeSettings("2025-09-30.clover", "rk_test_" + "a" * 24, ())
    http_layer = StripeHttp(stripe_settings, httpx.MockTransport(handle))
    return HttpStripeClient(stripe_settings, http=http_layer)


@pytest_asyncio.fixture
async def stripe_requests(seeded: AsyncEngine, http: httpx.AsyncClient) -> list[httpx.Request]:
    paid = {
        **fixture("subscriptions")[0], "status": "active", "period": "month",
        "stripe_customer_id": "cus_1", "stripe_subscription_id": "sub_1", "plan_code": "premium",
    }  # fmt: skip
    await post(http, "subscriptions", [paid])
    return []


def app_with_stripe(
    seeded: AsyncEngine,
    database_url: URL,
    tmp_path: Path,
    directory: Path,
    client: HttpStripeClient,
) -> httpx.AsyncClient:
    config = settings(database_url, tmp_path, directory)
    app = app_internal.create_app(config, engine=seeded, verifier=verifier(), stripe=client)
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://billing",
        headers=bearer(**MIGRATION_CLIENT),
    )  # fmt: skip


async def test_stripe_metadata_dry_run_does_not_call_stripe(
    seeded: AsyncEngine, database_url: URL, tmp_path: Path, migrations_directory: Path,
    http: httpx.AsyncClient, stripe_requests: list[httpx.Request],
) -> None:  # fmt: skip
    client = metadata_client(stripe_requests)
    account = fixture("subscriptions")[0]["account_sub"]
    async with app_with_stripe(seeded, database_url, tmp_path, migrations_directory, client) as api:
        response = await api.post(
            f"{PREFIX}/stripe-metadata", json={"dry_run": True, "accounts": [account]}
        )
    assert response.json() == {
        "dry_run": True,
        "accounts": [
            {"account_sub": account, "stripe_ids": ["cus_1", "sub_1"], "result": "planned"}
        ],
    }
    assert stripe_requests == []


async def test_stripe_metadata_apply_sets_nexus_sub_on_customer_and_subscription(
    seeded: AsyncEngine, database_url: URL, tmp_path: Path, migrations_directory: Path,
    http: httpx.AsyncClient, stripe_requests: list[httpx.Request],
) -> None:  # fmt: skip
    client = metadata_client(stripe_requests)
    account = fixture("subscriptions")[0]["account_sub"]
    async with app_with_stripe(seeded, database_url, tmp_path, migrations_directory, client) as api:
        response = await api.post(
            f"{PREFIX}/stripe-metadata", json={"dry_run": False, "accounts": [account]}
        )
    assert response.json()["accounts"][0]["result"] == "updated"
    bodies = {
        request.url.path: dict(parse_qsl(request.content.decode())) for request in stripe_requests
    }
    assert bodies["/v1/customers/cus_1"] == {
        "metadata[nexus_sub]": account, "metadata[nexus_source]": "nexus-billing",
    }  # fmt: skip
    assert bodies["/v1/subscriptions/sub_1"] == {
        "metadata[nexus_sub]": account, "metadata[nexus_plan_code]": "premium",
        "metadata[nexus_period]": "month",
    }  # fmt: skip
    keys = {request.headers["Idempotency-Key"] for request in stripe_requests}
    assert keys == {"nexus-migracja-cus_1", "nexus-migracja-sub_1"}


async def test_stripe_metadata_without_objects_reports_and_needs_no_stripe(
    http: httpx.AsyncClient,
) -> None:
    account = fixture("accounts")[1]["account_sub"]
    response = await http.post(
        f"{PREFIX}/stripe-metadata", json={"dry_run": False, "accounts": [account]}
    )
    assert response.json()["accounts"] == [{"account_sub": account, "result": "no_stripe_objects"}]


async def test_stripe_metadata_apply_without_stripe_client_returns_503(
    http: httpx.AsyncClient, stripe_requests: list[httpx.Request]
) -> None:
    account = fixture("subscriptions")[0]["account_sub"]
    response = await http.post(
        f"{PREFIX}/stripe-metadata", json={"dry_run": False, "accounts": [account]}
    )
    assert response.status_code == 503

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
