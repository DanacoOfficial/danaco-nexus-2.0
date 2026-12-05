<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/repository-template/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/repository-template

## Cel
Szkielet techniczny repozytoriów wewnętrznych `<element>/kod` Nexusa: układ katalogów z załącznika „Układ repozytorium i struktura kodu (model Vercel / Turborepo)” architektury, pliki wersji narzędzi, ustawienia kontroli jakości i deklaracja wydania. Nie zawiera kodu interfejsu ani motywów. Pliki mają przyrostek `.tmpl` i zmienne `{%nazwa%}`; renderuje je `nexus-releases repository create`. Szkielet nie zawiera przepływów GitHub Actions ani konfiguracji GitHuba: repozytoria `kod/` nie mają zdalnego (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”).

## Kto korzysta
Polecenia `nexus-releases repository create`, `repository check` i `repository check --fix` (kontrola jakości „Pliki szablonu”), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `files/` | pliki szkieletu z przyrostkiem `.tmpl`; dołączane do koła `nexus-releases` jako dane | danaco-official | tak |

Zmienne: `id`, `repository`, `layer`, `kinds`, `profiles` (z `../config/repositories.toml`), `python_minor`, `requires_python`, `node_version`, `node_engines`, `pnpm_version`, `turbo_version` (z `../config/tool-versions.toml`). Pliki zarządzane szkieletem (dryf wykrywa kontrola „Pliki szablonu”): `.npmrc`, `.quality-check.toml`, `lefthook.yml`, `turbo.json`, `ruff.toml`, `eslint.rules.mjs`; `package.json` i `eslint.config.mjs` kontrola sprawdza pod kątem zadań Turborepo i reguł rozmiaru. `repository create` w istniejącym katalogu dopisuje tylko brakujące pliki, a `repository check --fix` dogrywa pliki zarządzane do repozytoriów założonych wcześniej. Wersje interpreterów sprawdza kontrola „Wersje narzędzi”.

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
