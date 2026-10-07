# nexus-home/plany-i-platnosci/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platnosci.P01` | tak |
| `contract/` | testy `node --test` specyfikacji OpenAPI (brak tras usług w specyfikacji publicznej) | krok `platnosci.P01` | tak |
| `unit/` | testy bez bazy: ustawienia, podział tras między porty, uwierzytelnianie, klient Stripe (`httpx.MockTransport`), podpis webhooka, ustawienia Stripe, zgodność manifestu sekretów z jednostkami, okres nakładania sekretów webhooka, cennik, zgodność cen Stripe, trasa katalogu, fakty planów | krok `platnosci.P01` | tak |
| `postgres/` | testy na tymczasowym klastrze PostgreSQL 18: migracje, schemat, role, odtwarzanie planów z katalogu, import danych Nexus AI, gotowość, idempotencja, proces usługi | krok `platnosci.P01` | tak |
| `ledger/` | testy księgi kredytów na PostgreSQL: przydziały, idempotencja, niezmienniki (Hypothesis, 500 przykładów), wyścig pierwszej operacji konta (K6) | krok `platnosci.P05` | tak |
| `entitlements/` | testy katalogu uprawnień planów (`test_catalog.py`); opis w `entitlements/README.md` | krok `platnosci.U01` | tak |
| `fixtures/` | dane syntetyczne odwzorowujące inwentarz migracji (import 23 subskrypcji, 81 sald, 128 ruchów) | krok `platnosci.P04` | tak |
| `postgres_cluster.py`, `support.py`, `conftest.py` | fixtury klastra i pomocnicze funkcje testów | krok `platnosci.P01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
