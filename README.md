# nexus-browser

Nexus One w Nexusie 2.0: przeglądarka na Chromium 154 (nakładka), serwer Sync, serwer aktualizacji i pakowanie. Repozytorium powstało jako kopia historii dawnego `nexus-one` (Nexus 1.0, który pozostaje bez zmian) i jest przebudowywane według `architektura-one.md` rozdz. 2. Wartości składnika w rejestrze platformy mają identyfikator `one`.

| Katalog | Zawartość |
|---|---|
| `apps/browser/` | nakładka na Chromium: łatki (`patches/series`), nadpisania, kod `//nexus` (WebUI, logowanie OIDC, panel boczny), skrypty budowy, testy E2E; `third_party/nexus-design-system/` to czasowe źródło tokenów i marki do kroku `design.17` |
| `apps/sync-server/` | serwer protokołu Chromium Sync (NestJS, pakiet `@nexus/one-sync-server`): wyłącznie tryb Sync, bez modułów kont |
| `apps/update-server/` | serwer aktualizacji Omaha 4 w Go |
| `tools/packaging/` | pakowanie wydań Linux, Windows i Android |
| `tools/scripts/` | skan bezpieczeństwa (`security-scan.sh`), bramki dokumentacji |
| `deploy/` | wydanie i szablon jednostki serwera Sync |
| `extensions/premium.json` | deklaracja punktów rozszerzeń Premium |
| `docs/` | ADR, architektura, bezpieczeństwo, instrukcje; `docs/history/` zawiera notatki z czasów Nexusa 1.0 |

Znacznik `nexus-account-specyfikacja` wskazuje ostatni stan z modułami kont, portalem, chmurą i bramą modeli sprzed przebudowy.

## Praca

- Węzeł 26 i pnpm: `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm test`; Go dla `apps/update-server`: `go vet ./... && go test ./...`.
- Bramka jakości: `nexus-releases gate` (profile `go`, `node`, `shell`, `free` z `nexus-release.toml`).
- Drzewo Chromium (`chromium/`), `depot_tools/` i `logs/` są poza gitem: drzewo pobiera `apps/browser/scripts/sync.sh`, nakładkę nakłada `apps/browser/scripts/apply-patches.sh`.
