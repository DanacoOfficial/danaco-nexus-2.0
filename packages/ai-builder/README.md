<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/ai-builder/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ai-builder

## Cel
Biblioteka modułu builder Nexus AI (`nexus-ai-builder`): ustawienia, kontrole gotowości, metryki, aplikacje HTTP procesów API, hostingu i procesu roboczego oraz migracje (`nexus-builder-migrate`). Używana przez `services/ai-builder-api`, `services/ai-builder-hosting` i `services/ai-builder-worker`.

## Wymagania
Python 3.12, uv; baza PostgreSQL i Valkey w środowisku uruchomieniowym. Migracje: `databases/migrations/ai/builder`.

## Szybki start
```sh
uv sync --all-packages
uv run --package nexus-ai-builder nexus-builder-migrate --help
```

## Testy
```sh
bash tools/run-tests.sh packages/ai-builder
bash tools/run-tests.sh tests/integration/ai        # testy z bazą
```

## Zmienne środowiska
Przedrostek `DANACO_NEXUS_2_BUILDER_`: `ENVIRONMENT`, `API_HTTP_PORT`, `API_METRICS_PORT`, `BLOB_STORE_PATH`, `DATABASE_URL`, `VALKEY_URL`, `JWKS_URL`, `LOG_LEVEL`, `HEALTH_REFRESH_SECONDS`, `MIGRATOR_DATABASE_URL`, `MIGRATIONS_PATH`; wzór w `deploy/ai/builder.env.example`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
