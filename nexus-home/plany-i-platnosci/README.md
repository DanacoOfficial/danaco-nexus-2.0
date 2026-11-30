<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/plany-i-platnosci

Płatności i uprawnienia: plany, Stripe, Google Play, App Store, kredyty, limity. Składnik ekosystemu Nexus 2.0: katalog `nexus-home` repozytorium `danaco-nexus-2.0`.

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-platnosci.md`; plan wykonawczy: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-platnosci.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu”): `apps/` (programy), `packages/` (biblioteki), `openapi/` (opis API), `contracts/` (kontrakty), `migrations/` (migracje), `config/` (dane deklaratywne), `tests/` (testy), `deploy/` (wdrożenie), `docs/` (dokumentacja).

## Zasady
Zmiany trafiają do `main` po zielonej kontroli jakości; jednostką wydania jest cała aplikacja; pliki ≤ 400 linii; ekrany z kontrolą jakości „Działa i wygląda”.

## Testy
`UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-billing uv sync --python 3.12`, potem `uv run pytest` (testy PostgreSQL uruchamiają tymczasowy klaster przez `initdb` i `pg_ctl`) oraz `node --test tests/contract`. Zależność `nexus-api-contracts` pochodzi z indeksu pakietów `nexus` (`http://127.0.0.1:4874/simple/`).

## Kto korzysta
Zespół budowy Nexus 2.0, potok wydań, Nexus Home i aplikacje korzystające z uprawnień i kredytów.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |
| `.gitleaks.toml` | konfiguracja skanu sekretów gitleaks | danaco-official | tak |
| `.npmrc` | rejestr pakietów `@nexus` | danaco-official | tak |
| `.nvmrc` | wersja Node | danaco-official | tak |
| `.python-version` | wersja Pythona | danaco-official | tak |
| `README.md` | opis katalogu | danaco-official | tak |
| `apps/` | programy (osobno budowane i wdrażane) | danaco-official | tak |
| `config/` | konfiguracja i przykładowe ustawienia środowiska (bez sekretów) | danaco-official | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | danaco-official | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | danaco-official | tak |
| `docs/` | dokumentacja: ADR, architektura, instrukcje | danaco-official | tak |
| `eslint.config.mjs` | konfiguracja ESLint | danaco-official | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | danaco-official | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | danaco-official | tak |
| `migrations/` | migracje bazy | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | danaco-official | tak |
| `openapi/` | opis API generowany z kodu | danaco-official | tak |
| `package.json` | obszar roboczy pnpm i skrypty | danaco-official | tak |
| `packages/` | biblioteki obszaru roboczego | danaco-official | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | danaco-official | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | danaco-official | tak |
| `pyproject.toml` | obszar roboczy uv, ustawienia mypy i pytest | danaco-official | tak |
| `ruff.toml` | konfiguracja ruff | danaco-official | tak |
| `tests/` | testy przekrojowe | danaco-official | tak |
| `tsconfig.base.json` | wspólne ustawienia TypeScriptu | danaco-official | tak |
| `tsconfig.json` | projekt TypeScriptu korzenia | danaco-official | tak |
| `turbo.json` | zadania Turborepo | danaco-official | tak |
| `uv.lock` | zamek zależności uv | danaco-official | tak |
| `vitest.config.ts` | ustawienia Vitest | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
