<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           deploy/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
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
`deploy/release.conf` jest adapterem wdrożenia na serwer Danaco: przepisem dla programu `danaco-release` (klucze `PROJECT_GROUP`, `ELEMENTS`, `BUILD_<element>`, `ACTIVATE_<element>`, `UNITS_<element>_<etap>`, `HEALTH_<element>_<etap>`, `READERS_<element>`). Jedyne miejsce w repozytorium, które zna nazwy jednostek i adresy kontroli stanu serwera; ścieżek serwera nie zawiera. Elementy: `accounts`, `ai`, `billing`, `chat`, `cloud`, `design`, `home`, `one`.

- `deploy/steps/build-<element> ŹRÓDŁO WYJŚCIE` buduje wydanie elementu (koła Pythona i `requirements.txt` z `uv.lock`, pliki statyczne aplikacji, migracje, skrypt aktywacji, `VERSION`).
- `deploy/steps/activate-<element> ETAP KATALOG_WYDANIA` działa jako root przed restartem jednostek: tworzy środowisko Pythona wydania i stosuje migracje. Adresy baz ról migratora czyta ze zmiennych środowiska z pliku wskazanego przez `DANACO_NEXUS_2_ACTIVATION_ENV_FILE` albo z `config/activate.env` elementu w katalogu środowiska projektu (`.env.example`, sekcja „Wydania”).
- `deploy/steps/lib.sh` zawiera funkcje wspólne kroków.
- Dla elementów bez wpisów `UNITS_*` i `HEALTH_*` (billing, chat, cloud, design, home, one) przepis serwera dopisuje je razem z jednostkami w `danaco-config`.

Dotychczasowy potok `tools/release-pipeline` (rejestr wersji i kanałów `nexus-releases`) działa bez zmian do czasu przejścia produkcji na `danaco-release`.

## Zasady
- Skrypt budowy przyjmuje katalog wyjściowy jako argument i nie zakłada żadnej ścieżki środowiska.
- Skrypt nie zapisuje sekretów; wartości tajne podaje środowisko uruchomieniowe zmiennymi środowiska.
- Każda zmiana nazwy zmiennej środowiska wymaga zmiany odpowiedniego pliku `*.example`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
