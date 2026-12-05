<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/src/nexus_billing/migration_import/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# migration_import

## Cel
Trasy importu danych Nexus AI `/api/billing/v1/internal/import/*` na porcie wewnętrznym (kontrakt `architektura-platnosci.md`, rozdział „Migracja subskrypcji Stripe — kontrakt danych dla poza planem 2.0”).

## Kto korzysta
Skrypt migracji platformy (`platforma`, plan migracji r07) (klient `nexus-platform-migrations-service`, zakres `nexus.billing.internal`), tylko w oknie migracji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `routes.py` | router tras i wykonanie wsadu w jednej transakcji (`dry_run` cofa zapis) | danaco-official | tak |
| `schemas.py` | treść wsadów: `{dry_run, items}` do 500 rekordów (lejek: cztery listy, razem do 500) | danaco-official | tak |
| `outcome.py` | wynik wsadu `{accepted, skipped, errors, dry_run}`, rejestr pominięć, identyfikatory deterministyczne | danaco-official | tak |
| `subscriptions.py` | `subscriptions`: klucz `account_sub`; konto Free (`none` bez Stripe) i osierocone są pomijane | danaco-official | tak |
| `credits.py` | `credit-opening-balances` (saldo + wpis `opening_balance`), `credit-ledger-history` (klucz `source_id`, tylko odczyt) | danaco-official | tak |
| `stripe_events.py` | `stripe-events`: dziennik zdarzeń z ostatnich 90 dni | danaco-official | tak |
| `funnel.py` | `funnel`: konta testowe, źródła wejścia, zdarzenia, parametry marży | danaco-official | tak |
| `stripe_metadata.py` | `stripe-metadata`: zapis `nexus_sub` w obiektach Stripe, `dry_run` domyślnie włączony | danaco-official | tak |
| `summary.py` | `GET /summary`: liczności, sumy, pominięcia i skrót `sha256` historii ruchów | danaco-official | tak |

Rekord jest osierocony, gdy jego konto nie ma wiersza w `account_projection`; trafia do `skipped` z powodem `orphaned` i do `import_skipped_records`, a `summary` podaje liczbę i sumę. Skrót historii to `sha256` wierszy `<source_id>:<delta>\n` posortowanych po `source_id` jako tekście.

## Sprzątanie
Brak plików tymczasowych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
