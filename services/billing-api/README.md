<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# services/billing-api

## Cel
Pakiet `nexus_billing` (Python 3.12, FastAPI, SQLAlchemy 2 asyncio, asyncpg): trzy aplikacje na osobnych portach, wspólna konfiguracja, połączenie z bazą, uwierzytelnianie tokenami `nexus-identity`, `Idempotency-Key` w PostgreSQL i kontrole gotowości.

## Kto korzysta
Agenci budowy Nexus 2.0, jednostki systemd `danaco-nexus-billing` i `danaco-nexus-billing-webhooks`, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu i zależności | danaco-official | tak |
| `src/nexus_billing/app_public.py` | aplikacja portu HTTP (trasy klienta, `/health/*`) | danaco-official | tak |
| `src/nexus_billing/app_internal.py` | aplikacja portu wewnętrznego (trasy usług, `/metrics`) | danaco-official | tak |
| `src/nexus_billing/app_webhooks.py` | aplikacja portu webhooków | danaco-official | tak |
| `src/nexus_billing/app_common.py` | wspólny szkielet aplikacji i trasy `/health/*` | danaco-official | tak |
| `src/nexus_billing/serve.py` | uruchomienie ról `api` i `webhooks` | danaco-official | tak |
| `src/nexus_billing/config.py`, `db.py` | ustawienia `DANACO_NEXUS_2_BILLING_*`, silnik bazy | danaco-official | tak |
| `src/nexus_billing/auth/` | weryfikacja tokenów użytkowników i usług | danaco-official | tak |
| `src/nexus_billing/idempotency.py` | `Idempotency-Key` w tabeli `idempotency_requests` | danaco-official | tak |
| `src/nexus_billing/problems.py` | problem+json i `X-Request-Id` | danaco-official | tak |
| `src/nexus_billing/health.py`, `metrics.py` | kontrole gotowości i metryki | danaco-official | tak |
| `src/nexus_billing/stripe/client.py` | protokół `StripeClient` i implementacja REST `HttpStripeClient` | danaco-official | tak |
| `src/nexus_billing/stripe/http.py` | wywołania REST: uwierzytelnienie, `Idempotency-Key`, ponawianie, mapowanie błędów | danaco-official | tak |
| `src/nexus_billing/stripe/signature.py` | podpis webhooka z listą sekretów (bieżący i poprzedni) | danaco-official | tak |
| `src/nexus_billing/stripe/settings.py` | wersja API, klucz, sekrety webhooka, zgodność trybu klucza ze środowiskiem | danaco-official | tak |
| `src/nexus_billing/stripe/form.py`, `metrics.py` | kodowanie formularza Stripe, metryki wywołań | danaco-official | tak |
| `src/nexus_billing/credits/` | księga kredytów (`ledger.py`: saldo i ruchy w jednej transakcji) i przydziały (`grants.py`: plan, odnowienie, doładowanie, bilans otwarcia) | danaco-official | tak |
| `src/nexus_billing/catalog/` | cennik: wczytanie, walidator, budowa plików, zgodność cen Stripe, trasa `GET /api/billing/v1/catalog`, fakty planów | danaco-official | tak |
| `src/nexus_billing/cli.py` | polecenie `nexus-billing-cli` (`catalog check`, `catalog build`, `catalog stripe-prices`) | danaco-official | tak |
## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
