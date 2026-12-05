<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools

## Cel

Narzędzia deweloperskie i generatory repozytorium, które nie należą do żadnej aplikacji, usługi ani pakietu i nie trafiają do wydania. Każde narzędzie leży we własnym podkatalogu `tools/<nazwa>/` z plikiem `README.md` opisującym cel, wymagania, uruchomienie i zmienne środowiska.

## Wymagania

Wymagania zależą od narzędzia i są opisane w jego `README.md`. Skrypty powłoki wymagają bash w wersji 4 lub nowszej, skrypty Pythona wymagają Pythona 3.12 lub nowszego, skrypty Node.js wymagają Node.js 26.

## Szybki start

Z korzenia repozytorium uruchamia się narzędzie ścieżką względną, na przykład `tools/<nazwa>/<skrypt>`. Narzędzia nie czytają niczego spoza repozytorium poza zmiennymi środowiska wymienionymi w ich opisach.

## Wykaz

| Katalog | Rola |
|---|---|
| `release-pipeline/` | potok kontroli jakości, artefaktów i rejestru wydań (`nexus-releases`) |
| `repository-template/` | szablon nowego repozytorium składnika używany przez `release-pipeline` |
| `design-config/`, `design-codemods/` | wspólna konfiguracja narzędzi systemu wyglądu i kodemody |
| `home-site-checks/`, `home-site-content/`, `home-site-downloads/`, `home-site-media/`, `home-site-schema/`, `home-site-screenshots/` | kontrole, treści, pobrania, media, schematy i zrzuty ekranu witryny Nexus Home |
| `platform-check-retired-names/` | kontrola nazw wycofanych w kontraktach, platformie i potoku wydań |
| `account-panel-export-openapi.py`, `chat-generate-openapi.py`, `cloud-generate-openapi.py` | generatory dokumentów OpenAPI usług |
| `billing-eslint-rules.mjs`, `billing-gitleaks.toml`, `one-gitleaks.toml` | reguły kontroli kodu i sekretów składników |
| `one-security-scan.sh`, `one-verify-mermaid.sh`, `one-verify-research-paths.sh` | kontrole bezpieczeństwa i dokumentacji Nexus One |
| `run-tests.sh` | testy wszystkich składników albo wskazanych (`tools/run-tests.sh [fast] [składnik...]`) |
| `secret-scan.sh`, `secret-patterns.txt` | kontrola wzorców sekretów w zmianach (hak `pre-commit`) |

Hooki gita repozytorium leżą w katalogu `.githooks/` w korzeniu, a nie w tym katalogu.

## Polecenia budowy i testów

Narzędzia mają testy w `tools/<nazwa>/tests/`; polecenie testów podaje `README.md` narzędzia.

## Zmienne środowiska

Zmienne środowiska narzędzia, ich wartości domyślne i znaczenie opisuje `README.md` narzędzia; wzór wartości leży w pliku `.env.example` w korzeniu repozytorium.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
