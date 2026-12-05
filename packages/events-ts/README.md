<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/events-ts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/events (TypeScript)

## Cel
Biblioteka szyny zdarzeń Nexusa 2.0 (dokument „Wspólne dane i synchronizacja”, rozdział „Szyna zdarzeń na Valkey”) dla składników z backendem w TypeScripcie. Odpowiada 1:1 bibliotece `nexus-events` (Python): publikacja przez tabelę `event_outbox` w transakcji składnika, przekaźnik do Valkey Streams budzony `LISTEN/NOTIFY`, konsument grupy z idempotencją po `processed_events` (albo kluczem deduplikacji w Valkey), przejmowanie porzuconych wpisów (`XAUTOCLAIM`), strumień martwych wpisów po 10 nieudanych dostarczeniach, prefiks środowiska w nazwach strumieni, moduł cyklu życia konta (usunięcie i eksport z potwierdzeniem w `nexus-identity`) oraz metryki `nexus_events_*`.

Klient Valkey to `iovalkey` przez gniazdo uniksowe. Koperta i rejestr typów pochodzą z `@nexus/api-contracts`, niczego nie dublujemy. Polecenia operatora (`tail`, `pending`, `requeue`, `emit`, `acl`) zostają w Pythonie (`nexus-events`).

## Kto korzysta
Procesy `api` i `worker` składników w TypeScripcie (nadawcy i konsumenci) oraz zestawy zgodności usunięcia konta i szkieletu usługi.

## Konfiguracja
| Zmienna | Znaczenie |
|---|---|
| `DANACO_NEXUS_2_ENVIRONMENT` | `produkcja`, `test` albo `przedsionek`; `produkcja` nie ma prefiksu |
| `DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET` | gniazdo uniksowe instancji szyny |
| `DANACO_NEXUS_2_EVENTS_VALKEY_USER` | użytkownik ACL składnika (`nexus_<id>`) |
| `DANACO_NEXUS_2_EVENTS_VALKEY_PASSWORD_FILE` | plik z hasłem (0600); hasło nigdy nie idzie zmienną ani argumentem |

## Użycie
| Zadanie | Wywołanie |
|---|---|
| koperta z kontrolą rejestru | `buildEvent({ type: "cloud.file.created", source: "nexus-cloud/worker", subject, data })` |
| zapis w transakcji | `await new Outbox(environment).add(client, envelope)` |
| przekaźnik | `await new OutboxRelay({ databaseUrl, settings, metrics }).run()` |
| konsument | `await new Consumer({ group: "photos.ingest", handler, settings, pool }).run()`; `handler(envelope, tx)` działa w transakcji z `processed_events` |
| usunięcie konta | `onDeleted("cloud", deleteData, receipts)` jako handler grupy `cloud.events` |
| gotowość | `await checkBus(...)` (progi outboksu: 5 i 30 minut) |
| metryki | `new Metrics(component).render()` do `/metrics` szkieletu usługi |

## Testy
`pnpm --filter @nexus/events test` uruchamia testy na prawdziwym Valkey i PostgreSQL (instancje na gniazdach w katalogu tymczasowym; bez `valkey-server`, `initdb` i `pg_ctl` w `PATH` testy z usługami są pomijane). `resilience.test.ts` trwa ponad 2 minuty (przejęcie wpisu po zabitym konsumencie, restart Valkey z AOF przy dziesięciu tysiącach zdarzeń, przerwa szyny 70 s; długość przerwy: `DANACO_NEXUS_2_EVENTS_TEST_OUTAGE_SECONDS`). `cross-language.test.ts` używa partnera w Pythonie: `DANACO_NEXUS_2_EVENTS_TEST_PYTHON` (interpreter z `nexus-events`) albo `uv run --python 3.12 --no-sync python` w projekcie Pythona `services/platform-server/` (po `uv sync --all-groups` w `services/platform-server/`); gdy żaden interpreter nie importuje `nexus_events`, test jest pomijany, a przy `DANACO_NEXUS_2_EVENTS_TEST_REQUIRE_PYTHON=1` (pełna kontrola jakości) kończy się błędem.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig*.json`, `vitest.config.ts` | opis pakietu, kompilacja, testy | danaco-official | tak |
| `src/config.ts`, `streams.ts`, `connection.ts`, `timing.ts`, `logger.ts`, `valkey-reply.ts` | ustawienia, nazwy strumieni, klient Valkey, pomocnicze | danaco-official | tak |
| `src/registry.ts`, `envelope.ts` | rejestr typów, budowa i odczyt koperty | danaco-official | tak |
| `src/sql.ts`, `transaction.ts`, `outbox.ts`, `relay.ts` | schemat, transakcja, zapis w outboksie, przekaźnik | danaco-official | tak |
| `src/consumer.ts`, `monitoring.ts` | konsument grupy, odczyt stanu grup | danaco-official | tak |
| `src/account-lifecycle.ts`, `identity-receipts.ts` | usunięcie i eksport konta, klient HTTP tras `nexus-identity` | danaco-official | tak |
| `src/metrics.ts`, `health.ts` | metryki Prometheusa, kontrola gotowości | danaco-official | tak |
| `test/` | testy modułów, scenariuszy awarii i test krzyżowy z Pythonem | danaco-official | tak |
| `test/support/` | instancje Valkey i PostgreSQL, fixtury, partner Python `python/cross_peer.py` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. `dist/` i `node_modules/` powstają przy budowie i nie są w repozytorium. Instancje próbne testów znikają po teście.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
