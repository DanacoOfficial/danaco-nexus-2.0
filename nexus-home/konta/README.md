<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/konta

## Cel
Repozytorium składnika `identity` ekosystemu Nexus (warstwa `foundation`), założone ze szkieletu `nexus-releases repository create`. Układ katalogów i pliki narzędzi zarządza szkielet; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `apps/` | osobno budowane programy | danaco-official | tak |
| `packages/` | biblioteki | danaco-official | tak |
| `openapi/` | opis API generowany z kodu (`openapi.json` zaczyna się od pustych tras) | danaco-official | tak |
| `contracts/` | kontrakty własne składnika | danaco-official | tak |
| `migrations/` | migracje baz | danaco-official | tak |
| `tests/` | testy przekrojowe | danaco-official | tak |
| `tools/` | skrypty deweloperskie i budowy | danaco-official | tak |
| `deploy/` | szablony jednostek | danaco-official | tak |
| `docs/` | dokumentacja | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile kontroli jakości (bez `node` do czasu pakietu `@nexus/identity-client`), budowa, test dymny i migracje | danaco-official | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów JavaScript | danaco-official | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` i źródło pakietów wewnętrznych | danaco-official | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpretera i rejestr pakietów `@nexus` | danaco-official | tak |
| `eslint.config.mjs` | podstawowa konfiguracja ESLint dla profilu `node` | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości (`danaco-quality-check`) | danaco-official | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), plik zarządzany szkieletem | danaco-official | tak |
| `lefthook.yml` | haki git: kontrole przed zatwierdzeniem | danaco-official | tak |
| `ruff.toml` | konfiguracja ruff (lint i formatowanie Pythona) | danaco-official | tak |
| `turbo.json` | zadania Turborepo obszaru roboczego | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
