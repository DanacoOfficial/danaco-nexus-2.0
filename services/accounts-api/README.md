<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/accounts-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# accounts-api

## Cel
Usługa kont Nexus: serwer HTTP (porty publiczny i wewnętrzny), proces roboczy i migracje bazy. Polecenia: `accounts-api`, `accounts-worker`, `accounts-migrate`. Migracje: `databases/migrations/accounts`; API: `contracts/schemas/accounts/openapi.json`; budowa artefaktu: `deploy/accounts/build_artifact.py`.

## Wymagania
Python 3.12, uv, PostgreSQL 18 i Valkey (testy przekrojowe w `tests/integration/accounts` uruchamiają własne instancje).

## Szybki start
```sh
uv sync --all-packages
uv run --package accounts-api accounts-api        # serwer
uv run --package accounts-api accounts-migrate upgrade
```

## Testy
```sh
bash tools/run-tests.sh services/accounts-api           # testy jednostkowe
bash tools/run-tests.sh tests/integration/accounts      # testy z bazą i Valkey
```

## Zmienne środowiska
Przedrostek `DANACO_NEXUS_2_IDENTITY_`: `DANACO_NEXUS_2_IDENTITY_ENVIRONMENT`, `DANACO_NEXUS_2_IDENTITY_HTTP_PORT`, `DANACO_NEXUS_2_IDENTITY_INTERNAL_PORT`, `DANACO_NEXUS_2_IDENTITY_LOG_LEVEL`, `DANACO_NEXUS_2_IDENTITY_VALKEY_URL`, `DANACO_NEXUS_2_IDENTITY_VALKEY_PASSWORD`, adresy baz i klucze podpisu; sekrety podaje środowisko uruchomieniowe.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
