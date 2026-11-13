# nexus-home/konta/migrations

## Cel
Migracje baz danych z nagłówkiem fazy `expand`, `contract` albo `data`.

## Kto korzysta
Kontrola jakości 20, polecenie migracji potoku.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `versions/` | rewizje Alembic schematu `identity` (`0001_baseline.py`), polecenie `nexus-identity-migrate` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
