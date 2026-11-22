<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/panel-konta

## Cel
Nexus Home: panel konta, logowanie, plan i przełącznik aplikacji (`architektura-home.md`). Układ według załącznika „Układ repozytorium i struktura kodu” (architektura-nexus.md).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `app.manifest.json` | wpis rejestru aplikacji Nexus Home | danaco-official | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | danaco-official | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy uv, ustawienia mypy i pytest | danaco-official | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `turbo.json` | obszar roboczy pnpm i zadania Turborepo | danaco-official | tak |
| `nexus-release.toml`, `.quality-check.toml`, `lefthook.yml`, `ruff.toml`, `eslint.config.mjs`, `eslint.rules.mjs`, `tsconfig.base.json`, `tsconfig.json`, `vitest.config.ts` | pliki narzędzi, kontroli jakości, TypeScriptu i testów (część zarządzana szkieletem repozytorium) | danaco-official | tak |
| `.python-version`, `.nvmrc`, `.npmrc`, `.gitignore` | wersje narzędzi, rejestr pakietów i pliki pomijane przez git | danaco-official | tak |
| `apps/` | programy wdrażane: web (interfejs), api (serwer), worker (prace w tle) | danaco-official | tak |
| `packages/` | biblioteki repozytorium | danaco-official | tak |
| `openapi/` | opis API generowany z kodu | danaco-official | tak |
| `contracts/` | zdarzenia i oczekiwania wobec innych aplikacji | danaco-official | tak |
| `migrations/` | migracje bazy | danaco-official | tak |
| `tests/` | testy przekrojowe: contract, e2e, integration, vectors, visual | danaco-official | tak |
| `tools/` | skrypty budowy i pakowania | danaco-official | tak |
| `deploy/` | szablony jednostek i wpis rejestru składników | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
