<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/workspace

## Cel
Moduł `workspace` aplikacji Nexus AI: projekty i kod. Pakiety modułu: `domain/`, `api/`, `ui/`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `domain/` | pakiet Pythona `nexus_workspace_domain`: ustawienia (`WORKSPACE_*`), kontrole gotowości | danaco-official | tak |
| `api/` | pakiet Pythona `nexus_workspace_api`: fabryka aplikacji FastAPI, `/health/live`, `/health/ready`, metryki | danaco-official | tak |
| `ui/` | pakiet interfejsu (Vite, TypeScript): ścieżki API modułu | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.
