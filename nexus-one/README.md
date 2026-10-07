# nexus-one

Nexus One w Nexusie 2.0: przeglądarka na Chromium 154 (nakładka), serwer Sync, serwer aktualizacji i pakowanie. Repozytorium powstało jako kopia historii dawnego `nexus-one` (Nexus 1.0, który pozostaje bez zmian) i jest przebudowywane według `architektura-one.md` rozdz. 2. Wartości składnika w rejestrze platformy mają identyfikator `one`.

| Katalog | Zawartość |
|---|---|
| `apps/browser/` | nakładka na Chromium: łatki (`patches/series`), nadpisania, kod `//nexus` (WebUI, logowanie OIDC, panel boczny), skrypty budowy, testy E2E |
| `apps/sync-server/` | serwer protokołu Chromium Sync (NestJS, pakiet `@nexus/one-sync-server`): wyłącznie tryb Sync, bez modułów kont |
| `apps/update-server/` | serwer aktualizacji Omaha 4 w Go |
| `tools/packaging/` | miejsce pakowania wydań Linux, Windows i Android (kroki `one.11`, `one.12`, `one.26`) |
| `tools/scripts/` | skan bezpieczeństwa (`security-scan.sh`), kontrole dokumentacji (`verify-mermaid.sh`, `verify-research-paths.sh`) |
| `deploy/` | wydanie i szablon jednostki serwera Sync |
| `extensions/premium.json` | deklaracja punktów rozszerzeń Premium |
| `docs/` | ADR, architektura, bezpieczeństwo, instrukcje; `docs/history/` zawiera blokady B1–B14 i opis wdrożenia Sync z linii 1 |

Znacznik `nexus-account-specyfikacja` wskazuje ostatni stan z modułami kont, portalem, chmurą i bramą modeli sprzed przebudowy.

## Praca

- Node 26 i pnpm: `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm test`; Go dla `apps/update-server`: `go vet ./... && go test ./...`.
- Bramka jakości: `nexus-releases gate` z `repozytorium/wydania` (profile `go`, `node`, `free` z `nexus-release.toml`).
- Drzewo Chromium i `depot_tools/` leżą poza gitem w `materialy/chromium/`, `logs/` jest pomijany przez git: drzewo pobiera `apps/browser/scripts/sync.sh`, nakładkę nakłada `apps/browser/scripts/apply-patches.sh`.
