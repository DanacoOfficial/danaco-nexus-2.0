# nexus-cloud/migrations/versions

## Cel
Rewizje Alembic bazy `nexus_cloud`, każda z nagłówkiem fazy.

## Kto korzysta
Polecenie migracji z `nexus-release.toml`, kontrola jakości 20.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet usługi” | tak |
| `0001_event_bus_tables.py` | tabele `event_outbox` i `processed_events` w schemacie `app` (faza `expand`) | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.
