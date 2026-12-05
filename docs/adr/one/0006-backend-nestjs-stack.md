<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0006-backend-nestjs-stack.md -->
<!-- Responsibility:   Documents 0006-backend-nestjs-stack.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0006: Backend — NestJS, PostgreSQL, Redis, kontenery bezstanowe, gotowość multi-region

- Status: przyjęta
- Data: 2026-09-29

## Wynik decyzji

| Warstwa | Wybór | Uzasadnienie |
|---|---|---|
| Framework | NestJS 11 (TypeScript `strict`), adapter Fastify | moduły i DI, generowanie OpenAPI 3.1 z dekoratorów, Fastify szybszy od Express |
| Baza | PostgreSQL 17 | transakcje, `jsonb`, partycjonowanie, replikacja logiczna |
| Dostęp do bazy | Drizzle ORM + migracje SQL | typowane zapytania bez ukrytej magii; migracje jako pliki SQL w repozytorium |
| Pamięć podręczna, limity, kolejki | Redis 7 (zgodny Valkey) | rate limiting, blokady, kolejki BullMQ |
| Walidacja | `zod` (schematy żądań, konfiguracji środowiska) + `nestjs-zod` do OpenAPI | jeden schemat dla walidacji i kontraktu |
| Błędy | RFC 9457 Problem Details | spójny format we wszystkich usługach |
| Logi | `pino` (JSON) | strukturalne logi |
| Telemetria | OpenTelemetry SDK (traces, metrics) → OTLP | niezależność od dostawcy |
| Brzeg | Nginx (TLS 1.3, nagłówki, limity) | |
| Testy | Vitest (jednostkowe), Testcontainers (PostgreSQL, Redis, MinIO), Playwright (E2E) | |

## Bezstanowość i multi-region

- Stan wyłącznie w PostgreSQL, Redis i magazynie obiektów; brak sesji w pamięci procesu.
- `DANACO_NEXUS_2_REGION` w konfiguracji; identyfikatory encji to UUIDv7 (unikalne globalnie, sortowalne w czasie).
- Replikacja: region główny zapisuje, regiony dodatkowe mają repliki odczytu (streaming replication);
  przełączenie regionu głównego procedurą z runbooka. Użytkownik ma region macierzysty (`users.home_region`),
  zapisy kierowane do regionu macierzystego — zapobiega konfliktom zapisów wieloregionowych.

## Porównanie wariantów frameworka

| Kryterium | NestJS | Fastify bez frameworka | Go (chi) |
|---|---|---|---|
| OpenAPI z kodu | wbudowane | wtyczki | generatory zewnętrzne |
| Wspólny język z WebUI/portalami | tak | tak | nie |
| Struktura modułów przy wielu domenach | tak | ręczna | ręczna |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
