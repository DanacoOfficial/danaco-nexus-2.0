<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/platform-server/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# platform-server

## Cel
Biblioteka i polecenia platformy Nexus 2.0 niezależne od środowiska: rejestr składników (`components.json`), role i bazy PostgreSQL, ACL Valkey i szyny zdarzeń, tokeny Qdrant, kontrola manifestu sekretów. Katalogi środowiska przychodzą ze zmiennych środowiska; moduły nie zakładają ścieżek ani nazw kont.

## Wymagania
Python 3.12, uv. Testy z bazą wymagają `initdb` i `pg_ctl` w `PATH`.

## Szybki start
```sh
uv sync --all-packages
uv run --package nexus-platform-server python -c "import platform_server"
```

## Testy
```sh
bash tools/run-tests.sh services/platform-server
bash tools/run-tests.sh tests/integration/platform   # klastry PostgreSQL i zgodność ACL szyny zdarzeń
```

## Zmienne środowiska
`DANACO_NEXUS_2_ENVIRONMENTS_DIR`, `DANACO_NEXUS_2_SECRETS_DIR`, `DANACO_NEXUS_2_SOCKETS_DIR`, `DANACO_NEXUS_2_POSTGRESQL_DIR`, `DANACO_NEXUS_2_EVENT_REGISTRY_FILE`, `DANACO_NEXUS_2_PORT`; bez wartości domyślnych wskazujących konkretny serwer.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
