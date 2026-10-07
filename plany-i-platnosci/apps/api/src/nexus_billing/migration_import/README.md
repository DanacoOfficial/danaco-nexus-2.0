# migration_import

## Cel
Trasy importu danych Nexus AI `/api/billing/v1/internal/import/*` na porcie wewnętrznym (kontrakt `architektura-platnosci.md` część P rozdz. 6).

## Kto korzysta
Skrypt migracji platformy (`repozytorium/platforma`, plan migracji r07) (klient `nexus-platform-migrations-service`, zakres `nexus.billing.internal`), tylko w oknie migracji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `routes.py` | router tras i wykonanie wsadu w jednej transakcji (`dry_run` cofa zapis) | krok platnosci.P04 | tak |
| `schemas.py` | treść wsadów: `{dry_run, items}` do 500 rekordów (lejek: cztery listy, razem do 500) | krok platnosci.P04 | tak |
| `outcome.py` | wynik wsadu `{accepted, skipped, errors, dry_run}`, rejestr pominięć, identyfikatory deterministyczne | krok platnosci.P04 | tak |
| `subscriptions.py` | `subscriptions`: klucz `account_sub`; konto Free (`none` bez Stripe) i osierocone są pomijane | krok platnosci.P04 | tak |
| `credits.py` | `credit-opening-balances` (saldo + wpis `opening_balance`), `credit-ledger-history` (klucz `source_id`, tylko odczyt) | krok platnosci.P04 | tak |
| `stripe_events.py` | `stripe-events`: dziennik zdarzeń z ostatnich 90 dni | krok platnosci.P04 | tak |
| `funnel.py` | `funnel`: konta testowe, źródła wejścia, zdarzenia, parametry marży | krok platnosci.P04 | tak |
| `stripe_metadata.py` | `stripe-metadata`: zapis `nexus_sub` w obiektach Stripe, `dry_run` domyślnie włączony | krok platnosci.P04 | tak |
| `summary.py` | `GET /summary`: liczności, sumy, pominięcia i skrót `sha256` historii ruchów | krok platnosci.P04 | tak |

Rekord jest osierocony, gdy jego konto nie ma wiersza w `account_projection`; trafia do `skipped` z powodem `orphaned` i do `import_skipped_records`, a `summary` podaje liczbę i sumę. Skrót historii to `sha256` wierszy `<source_id>:<delta>\n` posortowanych po `source_id` jako tekście.

## Sprzątanie
Brak plików tymczasowych.
