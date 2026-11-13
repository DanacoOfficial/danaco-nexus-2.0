# nexus-home/plany-i-platnosci/migrations

## Cel
Migracje bazy.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `alembic.ini` | konfiguracja Alembic; środowisko (`env.py`) leży w `apps/api/src/nexus_billing/alembic_env/`, połączenie rolą migratora ze zmiennych `PG*` | krok „Szkielet nexus-billing” | tak |
| `versions/` | rewizje schematu (jeden łańcuch dla całego składnika): `0001` idempotencja, `0002` księga kredytów, `0003`–`0008` model danych płatności, uprawnień, kredytów, zdarzeń, lejka i rejestr pominięć importu, `0009` usunięcie kolumny `credit_ledger.unpaid` (faza contract) | kroki „Szkielet nexus-billing”, „Księga kredytów” i „Model danych płatności i trasy importu” | tak |
| `versions/0002_credit_ledger.py` | tabele `credit_balances` i `credit_ledger` (księga tylko dopisywana: rola aplikacji bez `UPDATE`/`DELETE`) | krok „Księga kredytów” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
