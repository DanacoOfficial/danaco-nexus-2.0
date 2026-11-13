# nexus-home/plany-i-platnosci

Płatności i uprawnienia: plany, Stripe, Google Play, App Store, kredyty, limity. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-home` (kopia w `repozytorium/nexus-home`).

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-platnosci.md` i kroków planu `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-platnosci.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu”): `apps/` (programy), `packages/` (biblioteki), `openapi/` (opis API), `contracts/` (kontrakty), `migrations/` (migracje), `config/` (dane deklaratywne), `tests/` (testy), `deploy/` (wdrożenie), `docs/` (dokumentacja). Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej kontroli jakości (rozstrzygnięcie „Wydanie całej aplikacji”); pliki ≤ 400 linii; ekrany z kontrolą jakości „Działa i wygląda” (rozstrzygnięcie „Działa i wygląda”).

## Testy
`UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-billing uv sync --python 3.12`, potem `uv run pytest` (testy PostgreSQL uruchamiają tymczasowy klaster przez `initdb` i `pg_ctl`) oraz `node --test tests/contract`. Zależność `nexus-api-contracts` pochodzi z indeksu pakietów `nexus` (`http://127.0.0.1:4874/simple/`).

## Kto korzysta
Zespół budowy Nexus 2.0 (kroki `platnosci.*`), potok wydań, Nexus Home i aplikacje korzystające z uprawnień i kredytów.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | szkielet repozytorium i kroki planu | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium i kroki planu | tak |
| `.gitleaks.toml` | konfiguracja skanu sekretów gitleaks | szkielet repozytorium i kroki planu | tak |
| `.npmrc` | rejestr pakietów `@nexus` | szkielet repozytorium i kroki planu | tak |
| `.nvmrc` | wersja Node | szkielet repozytorium i kroki planu | tak |
| `.python-version` | wersja Pythona | szkielet repozytorium i kroki planu | tak |
| `README.md` | opis katalogu | szkielet repozytorium i kroki planu | tak |
| `apps/` | programy (osobno budowane i wdrażane) | szkielet repozytorium i kroki planu | tak |
| `config/` | konfiguracja i przykładowe ustawienia środowiska (bez sekretów) | szkielet repozytorium i kroki planu | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | szkielet repozytorium i kroki planu | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | szkielet repozytorium i kroki planu | tak |
| `docs/` | dokumentacja: ADR, architektura, instrukcje | szkielet repozytorium i kroki planu | tak |
| `eslint.config.mjs` | konfiguracja ESLint | szkielet repozytorium i kroki planu | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | szkielet repozytorium i kroki planu | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | szkielet repozytorium i kroki planu | tak |
| `migrations/` | migracje bazy | szkielet repozytorium i kroki planu | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | szkielet repozytorium i kroki planu | tak |
| `openapi/` | opis API generowany z kodu | szkielet repozytorium i kroki planu | tak |
| `package.json` | obszar roboczy pnpm i skrypty | szkielet repozytorium i kroki planu | tak |
| `packages/` | biblioteki obszaru roboczego | szkielet repozytorium i kroki planu | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | szkielet repozytorium i kroki planu | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | szkielet repozytorium i kroki planu | tak |
| `pyproject.toml` | obszar roboczy uv, ustawienia mypy i pytest | szkielet repozytorium i kroki planu | tak |
| `ruff.toml` | konfiguracja ruff | szkielet repozytorium i kroki planu | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium i kroki planu | tak |
| `tsconfig.base.json` | wspólne ustawienia TypeScriptu | szkielet repozytorium i kroki planu | tak |
| `tsconfig.json` | projekt TypeScriptu korzenia | szkielet repozytorium i kroki planu | tak |
| `turbo.json` | zadania Turborepo | szkielet repozytorium i kroki planu | tak |
| `uv.lock` | zamek zależności uv | szkielet repozytorium i kroki planu | tak |
| `vitest.config.ts` | ustawienia Vitest | szkielet repozytorium i kroki planu | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
