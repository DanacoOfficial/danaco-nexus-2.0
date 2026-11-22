<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/plany-i-platnosci/migrations

## Cel
Migracje bazy.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `alembic.ini` | konfiguracja Alembic; środowisko (`env.py`) leży w `apps/api/src/nexus_billing/alembic_env/`, połączenie rolą migratora ze zmiennych `PG*` | danaco-official | tak |
| `versions/` | rewizje schematu (jeden łańcuch dla całego składnika): `0001` idempotencja, `0002` księga kredytów, `0003`–`0008` model danych płatności, uprawnień, kredytów, zdarzeń, lejka i rejestr pominięć importu, `0009` usunięcie kolumny `credit_ledger.unpaid` (faza contract) | danaco-official | tak |
| `versions/0002_credit_ledger.py` | tabele `credit_balances` i `credit_ledger` (księga tylko dopisywana: rola aplikacji bez `UPDATE`/`DELETE`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
