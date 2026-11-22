<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/plany-i-platnosci/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `contract/` | testy `node --test` specyfikacji OpenAPI (brak tras usług w specyfikacji publicznej) | danaco-official | tak |
| `unit/` | testy bez bazy: ustawienia, podział tras między porty, uwierzytelnianie, klient Stripe (`httpx.MockTransport`), podpis webhooka, ustawienia Stripe, zgodność manifestu sekretów z jednostkami, okres nakładania sekretów webhooka, cennik, zgodność cen Stripe, trasa katalogu, fakty planów | danaco-official | tak |
| `postgres/` | testy na tymczasowym klastrze PostgreSQL 18: migracje, schemat, role, odtwarzanie planów z katalogu, import danych Nexus AI, gotowość, idempotencja, proces usługi | danaco-official | tak |
| `ledger/` | testy księgi kredytów na PostgreSQL: przydziały, idempotencja, niezmienniki (Hypothesis, 500 przykładów), wyścig pierwszej operacji konta (scenariusz 50 równoległych pierwszych rezerwacji świeżego konta Premium: brak błędów 500, jeden wiersz `credit_balances`, brak przydziału `start`) | danaco-official | tak |
| `entitlements/` | testy katalogu uprawnień planów (`test_catalog.py`); opis w `entitlements/README.md` | danaco-official | tak |
| `fixtures/` | dane syntetyczne odwzorowujące inwentarz migracji (import 23 subskrypcji, 81 sald, 128 ruchów) | danaco-official | tak |
| `postgres_cluster.py`, `support.py`, `conftest.py` | fixtury klastra i pomocnicze funkcje testów | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
