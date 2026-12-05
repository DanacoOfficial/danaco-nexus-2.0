<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# deploy

## Cel
Przepisy budowy artefaktów składników, niezależne od środowiska uruchomieniowego. Jednostki systemowe, strony serwera WWW, wartości środowisk i sekrety nie należą do repozytorium: przychodzą ze środowiska uruchomieniowego, a ich nazwy i wzory opisują pliki `.env.example` w korzeniu i w tym katalogu.

## Układ
| Katalog | Zawartość |
|---|---|
| `accounts/` | budowa koła Pythona usługi `accounts-api` (`build_artifact.py`) i test przepisu |
| `ai/` | budowa artefaktu Nexus AI (`build_artifact.py`), wzory zmiennych `builder.env.example` i `workspace.env.example` |
| `billing/` | skrypt ról i bazy PostgreSQL usługi `billing-api` (`postgres/roles.sql`) |
| `chat/`, `cloud/` | opis budowy i uruchomienia usług `chat-api` i `cloud-api` |
| `design/` | budowa pakietów i aplikacji systemu wyglądu (`build-artifacts.sh`) |
| `home/` | budowa witryny Nexus Home (`build-home-site.mjs`), skrypt ról i bazy PostgreSQL (`postgres/`) |
| `one/` | budowa serwera synchronizacji, serwera aktualizacji i przeglądarki Nexus One; wzór zmiennych `env.example` |

## Wydania
Repozytorium nie ma jeszcze `deploy/release.conf` ani `deploy/steps/*`. Wydania elementów buduje i przyjmuje potok `tools/release-pipeline` (budowa artefaktu `nexus-releases artifact build`, przyjęcie `nexus-releases accept`), który prowadzi własny rejestr wersji i kanałów. Przepis dla narzędzia `danaco-release` (klucz `ELEMENTS` oraz kroki `build-<element>` i `activate-<element>`) wymaga decyzji o przejściu z tego potoku i o jednostkach elementów, więc powstanie w osobnym zadaniu razem z konfiguracją serwera.

## Zasady
- Skrypt budowy przyjmuje katalog wyjściowy jako argument i nie zakłada żadnej ścieżki środowiska.
- Skrypt nie zapisuje sekretów; wartości tajne podaje środowisko uruchomieniowe zmiennymi środowiska.
- Każda zmiana nazwy zmiennej środowiska wymaga zmiany odpowiedniego pliku `*.example`.
