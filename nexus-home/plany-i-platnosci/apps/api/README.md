# nexus-home/plany-i-platnosci/apps/api

## Cel
Pakiet `nexus_billing` (Python 3.12, FastAPI, SQLAlchemy 2 asyncio, asyncpg): trzy aplikacje na osobnych portach, wspólna konfiguracja, połączenie z bazą, uwierzytelnianie tokenami `nexus-identity`, `Idempotency-Key` w PostgreSQL i kontrole gotowości.

## Kto korzysta
Agenci budowy Nexus 2.0, jednostki systemd `danaco-nexus-billing` i `danaco-nexus-billing-webhooks`, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu i zależności | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/app_public.py` | aplikacja portu HTTP (trasy klienta, `/health/*`) | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/app_internal.py` | aplikacja portu wewnętrznego (trasy usług, `/metrics`) | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/app_webhooks.py` | aplikacja portu webhooków | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/app_common.py` | wspólny szkielet aplikacji i trasy `/health/*` | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/serve.py` | uruchomienie ról `api` i `webhooks` | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/config.py`, `db.py` | ustawienia `NEXUS_BILLING_*`, silnik bazy | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/auth/` | weryfikacja tokenów użytkowników i usług | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/idempotency.py` | `Idempotency-Key` w tabeli `idempotency_requests` | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/problems.py` | problem+json i `X-Request-Id` | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/health.py`, `metrics.py` | kontrole gotowości i metryki | krok „Szkielet nexus-billing” | tak |
| `src/nexus_billing/stripe/client.py` | protokół `StripeClient` i implementacja REST `HttpStripeClient` | krok „Klient Stripe i podpis” | tak |
| `src/nexus_billing/stripe/http.py` | wywołania REST: uwierzytelnienie, `Idempotency-Key`, ponawianie, mapowanie błędów | krok „Klient Stripe i podpis” | tak |
| `src/nexus_billing/stripe/signature.py` | podpis webhooka z listą sekretów (bieżący i poprzedni) | krok „Klient Stripe i podpis” | tak |
| `src/nexus_billing/stripe/settings.py` | wersja API, klucz, sekrety webhooka, zgodność trybu klucza ze środowiskiem | krok „Klient Stripe i podpis” | tak |
| `src/nexus_billing/stripe/form.py`, `metrics.py` | kodowanie formularza Stripe, metryki wywołań | krok „Klient Stripe i podpis” | tak |
| `src/nexus_billing/credits/` | księga kredytów (`ledger.py`: saldo i ruchy w jednej transakcji) i przydziały (`grants.py`: plan, odnowienie, doładowanie, bilans otwarcia) | krok „Księga kredytów” | tak |
| `src/nexus_billing/catalog/` | cennik: wczytanie, walidator, budowa plików, zgodność cen Stripe, trasa `GET /api/billing/v1/catalog`, fakty planów | krok „Katalog cennika” | tak |
| `src/nexus_billing/cli.py` | polecenie `nexus-billing-cli` (`catalog check`, `catalog build`, `catalog stripe-prices`) | krok „Katalog cennika” | tak |
## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
