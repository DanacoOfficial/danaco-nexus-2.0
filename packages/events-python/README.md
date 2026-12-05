<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/events-python/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# nexus-events (Python)

## Cel
Biblioteka szyny zdarzeń Nexusa 2.0 (dokument „Wspólne dane i synchronizacja”, rozdział „Szyna zdarzeń na Valkey”): publikacja przez tabelę `event_outbox` w transakcji składnika, przekaźnik do Valkey Streams budzony `pg_notify`, konsument grupy z idempotencją po `processed_events` (albo kluczem deduplikacji w Valkey), przejmowanie porzuconych wpisów (`XAUTOCLAIM`), strumień martwych wpisów po 10 nieudanych dostarczeniach, prefiks środowiska w nazwach strumieni, moduł `account_lifecycle` (usunięcie i eksport konta z potwierdzeniem w `nexus-identity`), metryki `nexus_events_*` i polecenie operatora `nexus-events`.

Kod korzysta z koperty i rejestru typów z `nexus-api-contracts` (`contracts/events/`), niczego nie dubluje.

## Kto korzysta
Procesy `api` i `worker` składników z backendem w Pythonie (nadawcy i konsumenci), operator szyny (`nexus-events`), biblioteka szyny zdarzeń w TypeScripcie (odpowiednik tego pakietu) oraz zestawy zgodności usunięcia konta i szkieletu usługi.

## Konfiguracja
| Zmienna | Znaczenie |
|---|---|
| `DANACO_NEXUS_2_ENVIRONMENT` | `produkcja`, `test` albo `przedsionek`; `produkcja` nie ma prefiksu, pozostałe dają `test:` i `staging:` |
| `DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET` | gniazdo uniksowe instancji szyny |
| `DANACO_NEXUS_2_EVENTS_VALKEY_USER` | użytkownik ACL składnika (`nexus_<id>`) |
| `DANACO_NEXUS_2_EVENTS_VALKEY_PASSWORD_FILE` | plik z hasłem (0600); hasło nigdy nie idzie zmienną ani argumentem |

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
| `pyproject.toml` | opis pakietu i polecenia `nexus-events` | danaco-official | tak |
| `src/nexus_events/config.py`, `streams.py`, `connection.py` | ustawienia, nazwy strumieni z prefiksem środowiska, klient Valkey | danaco-official | tak |
| `src/nexus_events/registry.py`, `envelope.py`, `encoding.py` | rejestr typów, budowa i odczyt koperty, pola wpisu strumienia | danaco-official | tak |
| `src/nexus_events/tables.py`, `outbox.py`, `relay.py`, `migrations.py` | tabele, zapis w outboksie, przekaźnik, migracja cyklu życia konta | danaco-official | tak |
| `src/nexus_events/consumer.py`, `monitoring.py` | konsument grupy, odczyt stanu grup | danaco-official | tak |
| `src/nexus_events/account_lifecycle.py`, `identity_receipts.py` | usunięcie i eksport konta, klient HTTP tras wewnętrznych `nexus-identity` | danaco-official | tak |
| `src/nexus_events/metrics.py`, `health.py` | metryki Prometheusa, kontrola gotowości | danaco-official | tak |
| `src/nexus_events/contract_check.py`, `contract_scan.py` | kontrola zgodności składnika z rejestrem typów (deklaracja `contracts/events.json`, skan AST wywołań `build_event` i `Consumer`, pola zakazane w schematach), używana przez `nexus-contract check-events` | danaco-official | tak |
| `src/nexus_events/acl.py`, `operator_commands.py`, `cli.py` | uprawnienia z rejestru, polecenia operatora | danaco-official | tak |
| `tests/` | testy na prawdziwym Valkey 9.1.2 i PostgreSQL 18 (`bus_fixtures.py` uruchamia instancje na gniazdach w katalogu tymczasowym; fixtury nie leżą w `conftest.py`, bo nazwa koliduje z `conftest` potoku); testy oznaczone `slow` trwają ponad minutę | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Instancje próbne testów znikają po teście.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
