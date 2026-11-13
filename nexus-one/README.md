# nexus-one

## Cel
Nexus One w Nexusie 2.0: przeglądarka na Chromium 154 (nakładka), serwer Sync, serwer aktualizacji i pakowanie. Repozytorium powstało jako kopia historii dawnego `nexus-one` (Nexus 1.0, który pozostaje bez zmian) i jest przebudowywane według `architektura-one.md` (rozdział „Repozytorium `nexus-one` i moduły”). Wartości składnika w rejestrze platformy mają identyfikator `one`.

| Katalog | Zawartość |
|---|---|
| `apps/browser/` | nakładka na Chromium: łatki (`patches/series`), nadpisania, kod `//nexus` (WebUI, logowanie OIDC, panel boczny), skrypty budowy, testy E2E |
| `apps/sync-server/` | serwer protokołu Chromium Sync (NestJS, pakiet `@nexus/one-sync-server`): wyłącznie tryb Sync, bez modułów kont |
| `apps/update-server/` | serwer aktualizacji Omaha 4 w Go |
| `tools/packaging/` | miejsce pakowania wydań Linux, Windows i Android (kroki „Pakowanie Linux i repozytorium apt/rpm”, „Windows: budowa, instalator, aktualizacje” i „Android”) |
| `tools/scripts/` | skan bezpieczeństwa (`security-scan.sh`), kontrole dokumentacji (`verify-mermaid.sh`, `verify-research-paths.sh`) |
| `deploy/` | wydanie i szablon jednostki serwera Sync |
| `extensions/premium.json` | deklaracja punktów rozszerzeń Premium |
| `docs/` | ADR, architektura, bezpieczeństwo, instrukcje; `docs/history/` zawiera wykaz blokad zewnętrznych i opis wdrożenia Sync z linii 1 |

Znacznik `nexus-account-specyfikacja` wskazuje ostatni stan z modułami kont, portalem, chmurą i proxy modeli sprzed przebudowy.

## Praca

- Node 26 i pnpm: `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm test`; Go dla `apps/update-server`: `go vet ./... && go test ./...`.
- Kontrola jakości: `nexus-releases gate` z `repozytorium/wydania` (profile `go`, `node`, `free` z `nexus-release.toml`).
- Drzewo Chromium i `depot_tools/` leżą poza gitem w `materialy/chromium/`, `logs/` jest pomijany przez git: drzewo pobiera `apps/browser/scripts/sync.sh`, nakładkę nakłada `apps/browser/scripts/apply-patches.sh`.

## Kto korzysta
Użytkownicy przeglądarki Nexus One (Sync, aktualizacje), zespół budowy (kroki planu Nexus One), potok wydań.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | szkielet repozytorium i kroki planu | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium i kroki planu | tak |
| `.gitleaksignore` | wyjątki skanu sekretów gitleaks | szkielet repozytorium i kroki planu | tak |
| `.npmrc` | rejestr pakietów `@nexus` | szkielet repozytorium i kroki planu | tak |
| `.nvmrc` | wersja Node | szkielet repozytorium i kroki planu | tak |
| `.prettierignore` | pliki pomijane przez Prettier | szkielet repozytorium i kroki planu | tak |
| `.prettierrc.json` | ustawienia Prettier | szkielet repozytorium i kroki planu | tak |
| `LICENSE` | licencja | szkielet repozytorium i kroki planu | tak |
| `README.md` | opis katalogu | szkielet repozytorium i kroki planu | tak |
| `apps/` | programy (osobno budowane i wdrażane) | szkielet repozytorium i kroki planu | tak |
| `config/` | konfiguracja i przykładowe ustawienia środowiska (bez sekretów) | szkielet repozytorium i kroki planu | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | szkielet repozytorium i kroki planu | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | szkielet repozytorium i kroki planu | tak |
| `docs/` | dokumentacja: ADR, architektura, instrukcje | szkielet repozytorium i kroki planu | tak |
| `eslint.config.mjs` | konfiguracja ESLint | szkielet repozytorium i kroki planu | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | szkielet repozytorium i kroki planu | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | szkielet repozytorium i kroki planu | tak |
| `go.mod` | moduł Go (`apps/update-server`) | szkielet repozytorium i kroki planu | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | szkielet repozytorium i kroki planu | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | szkielet repozytorium i kroki planu | tak |
| `openapi/` | opis API generowany z kodu | szkielet repozytorium i kroki planu | tak |
| `package.json` | obszar roboczy pnpm i skrypty | szkielet repozytorium i kroki planu | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | szkielet repozytorium i kroki planu | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | szkielet repozytorium i kroki planu | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | szkielet repozytorium i kroki planu | tak |
| `turbo.json` | zadania Turborepo | szkielet repozytorium i kroki planu | tak |
| `vitest.config.ts` | ustawienia Vitest | szkielet repozytorium i kroki planu | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
