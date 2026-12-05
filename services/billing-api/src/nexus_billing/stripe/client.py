# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/stripe/client.py
# Responsibility:   Implements client.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Klient Stripe: protokół operacji używanych przez Nexus Billing i jego implementacja REST.

Biblioteki `stripe` nie ma w zależnościach; Nexus rozmawia ze Stripe przez publiczne API REST
(`httpx`). Protokół `StripeClient` pozwala podstawić w testach atrapę bez sieci.
Każda operacja zmieniająca stan wymaga deterministycznego klucza idempotencji
(`nexus-billing:<operacja>:<identyfikator Nexusa>`), więc ponowienie po awarii nie tworzy drugiego
obiektu.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Protocol

import httpx

from nexus_billing.stripe.http import StripeHttp
from nexus_billing.stripe.settings import StripeSettings

DEFAULT_LIST_LIMIT = 100
MAX_LIST_LIMIT = 100


class StripeClient(Protocol):
    async def create_customer(
        self, email: str, name: str, metadata: Mapping[str, str], *, idempotency_key: str
    ) -> dict[str, Any]: ...

    async def get_customer(self, customer_id: str) -> dict[str, Any]:
        """Klient usunięty w Stripe ma pole `deleted`."""
        ...

    async def update_customer(
        self,
        customer_id: str,
        *,
        email: str = "",
        name: str = "",
        metadata: Mapping[str, str] | None = None,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Pusta wartość zostawia pole bez zmian; `metadata` dopisuje albo zmienia podane klucze."""
        ...

    async def delete_customer(
        self, customer_id: str, *, idempotency_key: str
    ) -> dict[str, Any]: ...

    async def create_checkout_session(
        self, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]: ...

    async def get_checkout_session(self, session_id: str) -> dict[str, Any]: ...

    async def create_portal_session(
        self,
        customer_id: str,
        return_url: str,
        flow: Mapping[str, Any] | None = None,
        *,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """`flow` to `flow_data` (`subscription_cancel` albo `payment_method_update`)."""
        ...

    async def get_subscription(self, subscription_id: str) -> dict[str, Any]:
        """Odpowiedź zawiera `RESPONSE_TIME_KEY`: chwilę według zegara Stripe (jak `created`
        zdarzeń)."""
        ...

    async def update_subscription(
        self, subscription_id: str, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]: ...

    async def cancel_subscription(
        self,
        subscription_id: str,
        *,
        prorate: bool,
        invoice_now: bool,
        idempotency_key: str,
    ) -> dict[str, Any]: ...

    async def list_subscriptions(
        self, created_gte: int, *, starting_after: str = "", limit: int = DEFAULT_LIST_LIMIT
    ) -> list[dict[str, Any]]:
        """Subskrypcje w każdym stanie utworzone od `created_gte` (uzgadnianie dobowe)."""
        ...

    async def preview_invoice(
        self, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]: ...

    async def list_invoices(self, customer_id: str, limit: int = 24) -> list[dict[str, Any]]: ...

    async def get_invoice(self, invoice_id: str) -> dict[str, Any]: ...

    async def list_credit_notes(self, invoice_id: str) -> list[dict[str, Any]]: ...

    async def find_promotion_code(self, code: str) -> dict[str, Any] | None:
        """Metoda zwraca aktywny kod promocyjny o danym zapisie z rozwiniętym kuponem albo
        `None`."""
        ...

    async def get_price(self, price_id: str) -> dict[str, Any]: ...

    async def list_prices(self, lookup_keys: Sequence[str]) -> list[dict[str, Any]]:
        """Metoda zwraca aktywne ceny o podanych kluczach wyszukiwania (zgodność z
        `pricing.json`)."""
        ...

    async def list_payment_methods(self, customer_id: str) -> list[dict[str, Any]]: ...

    async def get_payment_method(self, payment_method_id: str) -> dict[str, Any]: ...

    async def list_events(
        self,
        created_gte: int,
        *,
        types: Sequence[str] = (),
        starting_after: str = "",
        limit: int = DEFAULT_LIST_LIMIT,
    ) -> list[dict[str, Any]]: ...

    async def close(self) -> None: ...


class HttpStripeClient:
    """Klasa implementuje protokół na API REST Stripe."""

    def __init__(
        self,
        settings: StripeSettings,
        transport: httpx.AsyncBaseTransport | None = None,
        http: StripeHttp | None = None,
    ) -> None:
        self._http = http or StripeHttp(settings, transport)

    async def _list(
        self, template: str, params: Mapping[str, Any], path: Mapping[str, str] | None = None
    ) -> list[dict[str, Any]]:
        result = await self._http.request("GET", template, params, path=path)
        return [dict(item) for item in result.get("data", [])]

    async def create_customer(
        self, email: str, name: str, metadata: Mapping[str, str], *, idempotency_key: str
    ) -> dict[str, Any]:
        data: dict[str, Any] = {"metadata": dict(metadata)}
        if email:
            data["email"] = email
        if name:
            data["name"] = name
        return await self._http.request("POST", "/customers", data, idempotency_key=idempotency_key)

    async def get_customer(self, customer_id: str) -> dict[str, Any]:
        return await self._http.request("GET", "/customers/{id}", path={"id": customer_id})

    async def update_customer(
        self,
        customer_id: str,
        *,
        email: str = "",
        name: str = "",
        metadata: Mapping[str, str] | None = None,
        idempotency_key: str,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            field: value for field, value in (("email", email), ("name", name)) if value
        }
        if metadata:
            data["metadata"] = dict(metadata)
        return await self._http.request(
            "POST",
            "/customers/{id}",
            data,
            idempotency_key=idempotency_key,
            path={"id": customer_id},
        )

    async def delete_customer(self, customer_id: str, *, idempotency_key: str) -> dict[str, Any]:
        return await self._http.request(
            "DELETE", "/customers/{id}", idempotency_key=idempotency_key, path={"id": customer_id}
        )

    async def create_checkout_session(
        self, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        return await self._http.request(
            "POST", "/checkout/sessions", data, idempotency_key=idempotency_key
        )

    async def get_checkout_session(self, session_id: str) -> dict[str, Any]:
        return await self._http.request("GET", "/checkout/sessions/{id}", path={"id": session_id})

    async def create_portal_session(
        self,
        customer_id: str,
        return_url: str,
        flow: Mapping[str, Any] | None = None,
        *,
        idempotency_key: str,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {"customer": customer_id, "return_url": return_url, "locale": "pl"}
        if flow:
            data["flow_data"] = dict(flow)
        return await self._http.request(
            "POST", "/billing_portal/sessions", data, idempotency_key=idempotency_key
        )

    async def get_subscription(self, subscription_id: str) -> dict[str, Any]:
        return await self._http.request(
            "GET", "/subscriptions/{id}", with_time=True, path={"id": subscription_id}
        )

    async def update_subscription(
        self, subscription_id: str, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        return await self._http.request(
            "POST",
            "/subscriptions/{id}",
            data,
            idempotency_key=idempotency_key,
            path={"id": subscription_id},
        )

    async def cancel_subscription(
        self,
        subscription_id: str,
        *,
        prorate: bool,
        invoice_now: bool,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return await self._http.request(
            "DELETE",
            "/subscriptions/{id}",
            {"prorate": prorate, "invoice_now": invoice_now},
            idempotency_key=idempotency_key,
            path={"id": subscription_id},
        )

    async def list_subscriptions(
        self, created_gte: int, *, starting_after: str = "", limit: int = DEFAULT_LIST_LIMIT
    ) -> list[dict[str, Any]]:
        params = {
            "status": "all",
            "created": {"gte": created_gte},
            "limit": limit,
            "starting_after": starting_after or None,
        }
        return await self._list("/subscriptions", params)

    async def preview_invoice(
        self, data: Mapping[str, Any], *, idempotency_key: str
    ) -> dict[str, Any]:
        # Od wersji API 2025-03-31 podgląd nadchodzącej faktury to wyłącznie POST
        # /invoices/create_preview.
        return await self._http.request(
            "POST", "/invoices/create_preview", data, idempotency_key=idempotency_key
        )

    async def list_invoices(self, customer_id: str, limit: int = 24) -> list[dict[str, Any]]:
        return await self._list("/invoices", {"customer": customer_id, "limit": limit})

    async def get_invoice(self, invoice_id: str) -> dict[str, Any]:
        return await self._http.request("GET", "/invoices/{id}", path={"id": invoice_id})

    async def list_credit_notes(self, invoice_id: str) -> list[dict[str, Any]]:
        return await self._list("/credit_notes", {"invoice": invoice_id})

    async def find_promotion_code(self, code: str) -> dict[str, Any] | None:
        found = await self._list("/promotion_codes", {"code": code, "active": True, "limit": 1})
        if not found:
            return None
        promotion_code = found[0]
        # Od 2025-09-30.clover kupon stoi w promotion.coupon jako sam identyfikator. Dociągamy go
        # osobno, bo rozwinięcie (expand) tego pola starsza wersja API odrzuca.
        promotion = promotion_code.get("promotion")
        if (
            isinstance(promotion, dict)
            and isinstance(promotion.get("coupon"), str)
            and promotion["coupon"]
        ):
            coupon = await self._http.request(
                "GET", "/coupons/{id}", path={"id": promotion["coupon"]}
            )
            promotion_code["promotion"] = {**promotion, "coupon": coupon}
        return promotion_code

    async def get_price(self, price_id: str) -> dict[str, Any]:
        return await self._http.request("GET", "/prices/{id}", path={"id": price_id})

    async def list_prices(self, lookup_keys: Sequence[str]) -> list[dict[str, Any]]:
        params = {"lookup_keys": list(lookup_keys), "active": True, "limit": MAX_LIST_LIMIT}
        return await self._list("/prices", params)

    async def list_payment_methods(self, customer_id: str) -> list[dict[str, Any]]:
        return await self._list(
            "/customers/{id}/payment_methods",
            {"type": "card", "limit": 10},
            path={"id": customer_id},
        )

    async def get_payment_method(self, payment_method_id: str) -> dict[str, Any]:
        return await self._http.request(
            "GET", "/payment_methods/{id}", path={"id": payment_method_id}
        )

    async def list_events(
        self,
        created_gte: int,
        *,
        types: Sequence[str] = (),
        starting_after: str = "",
        limit: int = DEFAULT_LIST_LIMIT,
    ) -> list[dict[str, Any]]:
        params = {
            "created": {"gte": created_gte},
            "types": list(types) or None,
            "limit": limit,
            "starting_after": starting_after or None,
        }
        return await self._list("/events", params)

    async def close(self) -> None:
        await self._http.close()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
