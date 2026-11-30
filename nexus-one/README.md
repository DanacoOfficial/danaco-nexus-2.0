<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-one

## Cel
Nexus One w Nexusie 2.0: przeglądarka na Chromium 154 (nakładka), serwer Sync, serwer aktualizacji i pakowanie. Repozytorium powstało jako kopia historii dawnego `nexus-one` (Nexus 1.0, który pozostaje bez zmian) i jest przebudowywane według `architektura-one.md` (rozdział „Repozytorium `nexus-one` i moduły”). Wartości składnika w rejestrze platformy mają identyfikator `one`.

| Katalog | Zawartość |
|---|---|
| `apps/browser/` | nakładka na Chromium: łatki (`patches/series`), nadpisania, kod `//nexus` (WebUI, logowanie OIDC, panel boczny), skrypty budowy, testy E2E |
| `apps/sync-server/` | serwer protokołu Chromium Sync (NestJS, pakiet `@nexus/one-sync-server`): wyłącznie tryb Sync, bez modułów kont |
| `apps/update-server/` | serwer aktualizacji Omaha 4 w Go |
| `tools/packaging/` | miejsce pakowania wydań Linux, Windows i Android |
| `tools/scripts/` | skan bezpieczeństwa (`security-scan.sh`), kontrole dokumentacji (`verify-mermaid.sh`, `verify-research-paths.sh`) |
| `deploy/` | wydanie i szablon jednostki serwera Sync |
| `extensions/premium.json` | deklaracja punktów rozszerzeń Premium |
| `docs/` | ADR, architektura, bezpieczeństwo, instrukcje; `docs/history/BLOCKERS.md` zawiera wykaz blokad zewnętrznych |

Znacznik `nexus-account-specyfikacja` wskazuje ostatni stan z modułami kont, portalem, chmurą i proxy modeli sprzed przebudowy.

## Praca

- Node 26 i pnpm: `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm test`; Go dla `apps/update-server`: `go vet ./... && go test ./...`.
- Kontrola jakości: `nexus-releases gate` z katalogu `wydania` repozytorium (profile `go`, `node`, `free` z `nexus-release.toml`).
- Drzewo Chromium i `depot_tools/` leżą poza gitem w `materialy/chromium/`, `logs/` jest pomijany przez git: drzewo pobiera `apps/browser/scripts/sync.sh`, nakładkę nakłada `apps/browser/scripts/apply-patches.sh`.

## Kto korzysta
Użytkownicy przeglądarki Nexus One (Sync, aktualizacje), zespół budowy, potok wydań.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |
| `.gitleaksignore` | wyjątki skanu sekretów gitleaks | danaco-official | tak |
| `.npmrc` | rejestr pakietów `@nexus` | danaco-official | tak |
| `.nvmrc` | wersja Node | danaco-official | tak |
| `.prettierignore` | pliki pomijane przez Prettier | danaco-official | tak |
| `.prettierrc.json` | ustawienia Prettier | danaco-official | tak |
| `LICENSE` | licencja | danaco-official | tak |
| `README.md` | opis katalogu | danaco-official | tak |
| `apps/` | programy (osobno budowane i wdrażane) | danaco-official | tak |
| `config/` | konfiguracja i przykładowe ustawienia środowiska (bez sekretów) | danaco-official | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | danaco-official | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | danaco-official | tak |
| `docs/` | dokumentacja: ADR, architektura, instrukcje | danaco-official | tak |
| `eslint.config.mjs` | konfiguracja ESLint | danaco-official | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | danaco-official | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | danaco-official | tak |
| `go.mod` | moduł Go (`apps/update-server`) | danaco-official | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | danaco-official | tak |
| `openapi/` | opis API generowany z kodu | danaco-official | tak |
| `package.json` | obszar roboczy pnpm i skrypty | danaco-official | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | danaco-official | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | danaco-official | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | danaco-official | tak |
| `turbo.json` | zadania Turborepo | danaco-official | tak |
| `vitest.config.ts` | ustawienia Vitest | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
