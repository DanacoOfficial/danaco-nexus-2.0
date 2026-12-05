<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner.png" alt="Danaco Nexus 2.0" width="100%">
</picture>
</p>

> **About.** Danaco Nexus 2.0: monorepo of Nexus 2.0 applications, services, shared packages, contracts, tests and documentation. Part of [Danaco Official](https://github.com/DanacoOfficial), owned by Danaco Holding Group sp. z o.o. The documentation below is written in Polish.

# Danaco Nexus 2.0

Repozytorium zawiera wszystkie składniki Nexus 2.0. Każda aplikacja i usługa jest budowana i testowana niezależnie od pozostałych. Repozytorium nie zawiera ścieżek ani nazw żadnego serwera: działa w dowolnym klonie, a konfiguracja zależna od środowiska przychodzi ze zmiennych środowiska opisanych w `.env.example`.

## Układ

| Katalog | Zawartość |
|---|---|
| `apps/` | aplikacje: `account-panel-login`, `account-panel-web` (panel konta), `chat-web`, `cloud-web`, `design-docs`, `design-gallery`, `home-site` (witryna Nexus Home), `one-browser` (przeglądarka Nexus One) |
| `services/` | usługi serwerowe: `accounts-api`, `account-panel-api`, `billing-api`, `chat-api`, `cloud-api`, `platform-server`, `ai-audio-api`, `ai-builder-api`, `ai-builder-hosting`, `ai-builder-worker`, `ai-studio-api`, `ai-video-api`, `ai-workspace-api`, `one-sync-server`, `one-update-server` |
| `packages/` | kod używany przez co najmniej dwa składniki: kontrakty (`api-contracts-*`, `app-contract-*`, `events-*`), system wyglądu (`design-*`), biblioteki klientów i modułów (`billing-*`, `account-panel-preferences-client`, `ai-*`) |
| `contracts/` | `schemas/` (schematy zdarzeń, API i rozszerzeń) oraz `fixtures/` (przykładowe komunikaty do testów) |
| `databases/migrations/` | migracje baz, po jednym katalogu na bazę |
| `tests/` | testy przekrojowe: `integration/`, `e2e/`, `contract/` |
| `docs/` | `architecture/`, `adr/`, `runbooks/` |
| `design/` | znak i identyfikacja (`brand/`) |
| `deploy/` | przepisy budowy artefaktów składników niezależne od środowiska (`deploy/README.md`) |
| `tools/` | narzędzia developerskie, kontrole i generatory, potok kontroli jakości i wydań (`release-pipeline/`) |
| `.github/`, `.githooks/` | kontrola PR, szablony, hooki `pre-commit` i `pre-push` |

Zależności: aplikacja nie importuje innej aplikacji ani usługi; usługa nie importuje aplikacji; pakiet nie importuje aplikacji ani usług; komunikacja aplikacji z usługą przechodzi przez typy z `contracts/`.

## Wymagania

- Node.js 26 i pnpm 12 (`.nvmrc`, `packageManager` w `package.json`);
- Python 3.12 i `uv`;
- Go (usługa `one-update-server`);
- gitleaks, ruff, shellcheck (hooki i kontrola PR).

## Szybki start

```sh
cp .env.example .env                  # uzupełnij wartości lokalne
pnpm install                          # zależności składników TypeScript
uv sync --all-packages                # zależności składników Pythona
git config core.hooksPath .githooks   # hooki
bash tools/run-tests.sh               # testy wszystkich składników
bash tools/run-tests.sh services/chat-api   # testy jednego składnika
```

Każdy składnik ma własny `README.md` z poleceniami budowy i testów oraz listą zmiennych środowiska.

## Dokumentacja

Wejście: `docs/README.md`. Wiążący słownik nazw: `docs/architecture/naming-glossary.md`. Zasady pracy: `CONTRIBUTING.md`. Zgłaszanie podatności: `SECURITY.md`. Historia zmian: `CHANGELOG.md`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
