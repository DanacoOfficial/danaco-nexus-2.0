# nexus-events (Python)

## Cel
Biblioteka szyny zdarzeń Nexusa 2.0 (dokument „Wspólne dane i synchronizacja”, rozdział „Szyna zdarzeń na Valkey”): publikacja przez tabelę `event_outbox` w transakcji składnika, przekaźnik do Valkey Streams budzony `pg_notify`, konsument grupy z idempotencją po `processed_events` (albo kluczem deduplikacji w Valkey), przejmowanie porzuconych wpisów (`XAUTOCLAIM`), strumień martwych wpisów po 10 nieudanych dostarczeniach, prefiks środowiska w nazwach strumieni, moduł `account_lifecycle` (usunięcie i eksport konta z potwierdzeniem w `nexus-identity`), metryki `nexus_events_*` i polecenie operatora `nexus-events`.

Kod korzysta z koperty i rejestru typów z `nexus-api-contracts` (`contracts/events/`), niczego nie dubluje.

## Kto korzysta
Procesy `api` i `worker` składników z backendem w Pythonie (nadawcy i konsumenci), operator szyny (`nexus-events`), biblioteka szyny zdarzeń w TypeScripcie (odpowiednik tego pakietu) oraz zestawy zgodności usunięcia konta i szkieletu usługi.

## Konfiguracja
| Zmienna | Znaczenie |
|---|---|
| `NEXUS_ENVIRONMENT` | `produkcja`, `test` albo `przedsionek`; `produkcja` nie ma prefiksu, pozostałe dają `test:` i `staging:` |
| `NEXUS_EVENTS_VALKEY_SOCKET` | gniazdo uniksowe instancji szyny |
| `NEXUS_EVENTS_VALKEY_USER` | użytkownik ACL składnika (`nexus_<id>`) |
| `NEXUS_EVENTS_VALKEY_PASSWORD_FILE` | plik z hasłem (0600); hasło nigdy nie idzie zmienną ani argumentem |

## Użycie
| Zadanie | Wywołanie |
|---|---|
| koperta z kontrolą rejestru | `build_event("cloud.file.created", source="nexus-cloud/worker", subject=sub, data={...})` |
| zapis w transakcji | `await Outbox(environment).add(session, envelope)` |
| przekaźnik | `await OutboxRelay(database_url, settings, metrics).run()` |
| konsument | `await Consumer("photos.ingest", handler, settings, session_factory=sessions).run()`; `handler(envelope, session)` działa w transakcji z `processed_events` |
| usunięcie konta | `Consumer("cloud.events", on_deleted("cloud", delete_data, receipts), ...)`; `delete_data(session, sub)` zwraca `counts` |
| gotowość | `await check_bus(valkey, sessions, [consumer])` (progi outboksu: 5 i 30 minut) |
| metryki | `Metrics(component).render()` do `/metrics` szkieletu usługi |
| operator | `nexus-events tail|pending|requeue|emit|acl` |

Migracje: `nexus_api_contracts.outbox_migration.upgrade(op)` (`event_outbox`, `processed_events`) oraz `nexus_events.migrations.upgrade(op)` (`account_lifecycle_runs`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu i polecenia `nexus-events` | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/config.py`, `streams.py`, `connection.py` | ustawienia, nazwy strumieni z prefiksem środowiska, klient Valkey | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/registry.py`, `envelope.py`, `encoding.py` | rejestr typów, budowa i odczyt koperty, pola wpisu strumienia | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/tables.py`, `outbox.py`, `relay.py`, `migrations.py` | tabele, zapis w outboksie, przekaźnik, migracja cyklu życia konta | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/consumer.py`, `monitoring.py` | konsument grupy, odczyt stanu grup | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/account_lifecycle.py`, `identity_receipts.py` | usunięcie i eksport konta, klient HTTP tras wewnętrznych `nexus-identity` | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/metrics.py`, `health.py` | metryki Prometheusa, kontrola gotowości | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `src/nexus_events/contract_check.py`, `contract_scan.py` | kontrola zgodności składnika z rejestrem typów (deklaracja `contracts/events.json`, skan AST wywołań `build_event` i `Consumer`, pola zakazane w schematach), używana przez `nexus-contract check-events` | krok polecenia `nexus-contract check-events` | tak |
| `src/nexus_events/acl.py`, `operator_commands.py`, `cli.py` | uprawnienia z rejestru, polecenia operatora | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `tests/` | testy na prawdziwym Valkey 9.1.2 i PostgreSQL 18 (`bus_fixtures.py` uruchamia instancje na gniazdach w katalogu tymczasowym; fixtury nie leżą w `conftest.py`, bo nazwa koliduje z `conftest` potoku); testy oznaczone `slow` trwają ponad minutę | krok biblioteki szyny zdarzeń w Pythonie | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Instancje próbne testów znikają po teście.
