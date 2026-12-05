<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/account-panel-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# account-panel-api

## Cel
Serwer BFF panelu konta Nexus Home (FastAPI): profil, powiadomienia, preferencje i kontrola stanu. Dokument API: `contracts/schemas/account-panel/openapi.json`; migracje bazy: `databases/migrations/account-panel` (Alembic, `alembic.ini` w tym katalogu); role i baza PostgreSQL: `deploy/home/postgres/roles.sql`.

## Wymagania
Python 3.12, uv, PostgreSQL 18 (testy bazy uruchamiają własny klaster, wymagają `initdb` i `pg_ctl` w `PATH`).

## Szybki start
```sh
uv sync --all-packages
uv run --package nexus-home-api python -m home_api    # serwer na porcie z DANACO_NEXUS_2_HOME_HTTP_PORT
```

## Testy
```sh
bash tools/run-tests.sh services/account-panel-api
```

## Zmienne środowiska
Zmienne mają przedrostek `DANACO_NEXUS_2_HOME_` (`DANACO_NEXUS_2_HOME_ENVIRONMENT`, `DANACO_NEXUS_2_HOME_HTTP_PORT`, adresy baz aplikacji i migratora); wzór w `.env.example`. Ścieżka tymczasowa testów powinna być krótka: gniazda PostgreSQL mają limit długości ścieżki.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
