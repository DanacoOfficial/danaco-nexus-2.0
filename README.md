# Nexus One

Przeglądarka Danaco na Chromium 154 z kontem, synchronizacją, chmurą i agentem Danaco Nexus (ADR-0042, ADR-0049).
Jedno repozytorium całego projektu (ADR-0052).

| Katalog | Zawartość |
|---|---|
| `nexus-one-browser/` | nakładka na Chromium: łatki (`patches/series`), nadpisania, kod `//nexus` (WebUI, logowanie OIDC, panel asystenta), pakowanie, testy E2E |
| `nexus-account/` | NestJS: serwer Sync Nexus One (`dist/sync-main.js`, tokeny Danaco Nexus) oraz implementacja referencyjna kont |
| `nexus-cloud/`, `nexus-copilot/` | implementacje referencyjne chmury i bramy modeli (zastępowane przez API Nexusa, ADR-0042) |
| `nexus-design-system/` | tokeny, motywy, komponenty Lit/React, znak „satelita” i assety marki |
| `nexus-infra/` | serwer aktualizacji (Go), wdrożenie Sync na danaco-nexus, Compose, Helm, Terraform, Nginx |
| `docs/` | research, architektura, ADR (`docs/adr/`, indeks w `DECISIONS.md`), bezpieczeństwo, wydajność, walidacja |
| `scripts/` | bramki dokumentacji i skan bezpieczeństwa (`security-scan.sh`) |

Stan prac: `PROGRESS.md`, blokady: `BLOCKERS.md`. Środowisko, polecenia budowy i testów każdego komponentu:
`CLAUDE.md` (sekcje „Środowisko” i „Polecenia per repozytorium”) oraz `docs/development/przewodnik-dewelopera.md`.

Drzewo Chromium (`chromium/`), `depot_tools/` i `logs/` są poza gitem: drzewo pobiera
`nexus-one-browser/scripts/sync.sh`, nakładkę nakłada `nexus-one-browser/scripts/apply-patches.sh`.

## CI

GitHub Actions (`.github/workflows/`): potok na komponent uruchamiany zmianami w jego katalogu (testy z
Testcontainers, E2E portalu, budowa, lint, typy; obrazy skanowane Trivy przed publikacją w `ghcr.io/danacogroup`),
`security` (semgrep, gitleaks) dla każdej zmiany oraz ręczne `release-linux` na runnerze własnym `nexus-build`.
