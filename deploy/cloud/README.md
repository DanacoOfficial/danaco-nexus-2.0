<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           deploy/cloud/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# deploy/cloud

## Cel
Opis budowy elementów Nexus Cloud niezależny od serwera: usługa `services/cloud-api` (procesy `nexus-cloud-api` i `nexus-cloud-worker`) oraz moduł interfejsu `apps/cloud-web`. Przepisy wdrożenia konkretnego serwera (jednostki, strony HTTP, instalacja instancji Nextcloud) nie należą do repozytorium.

## Budowa usługi
```
uv build --package nexus-cloud-api --out-dir dist/cloud-api
```
Wynikiem jest pakiet wheel `nexus_cloud_api` z poleceniami `nexus-cloud-api` i `nexus-cloud-worker`.

## Migracje bazy
Przed uruchomieniem nowej wersji usługi:
```
alembic -c databases/migrations/cloud/alembic.ini upgrade head
```
Środowisko Alembic łączy się rolą migracyjną ze zmiennych `PG*` (`PGHOST`, `PGUSER`, `PGDATABASE` i pozostałe zmienne libpq).

## Kontrola stanu po uruchomieniu
- `GET /health/ready?kind=light` na porcie API (kontrola lekka); `kind=heavy` wykonuje próbę zapisu przez konto kontrolne;
- `GET /metrics` (format Prometheus) na porcie wewnętrznym.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
