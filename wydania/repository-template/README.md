# wydania/repository-template

## Cel
Szkielet techniczny repozytoriów wewnętrznych `<element>/kod` Nexusa: układ katalogów z zał. A.13 architektury, pliki wersji narzędzi, ustawienia kontroli jakości i deklaracja wydania. Nie zawiera kodu interfejsu ani motywów. Pliki mają przyrostek `.tmpl` i zmienne `{%nazwa%}`; renderuje je `nexus-releases repository create`. Szkielet nie zawiera przepływów GitHub Actions ani konfiguracji GitHuba: repozytoria `kod/` nie mają zdalnego (rozstrzygnięcie 28).

## Kto korzysta
Polecenia `nexus-releases repository create`, `repository check` i `repository check --fix` (kontrola jakości 2), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.W06` | tak |
| `files/` | pliki szkieletu z przyrostkiem `.tmpl`; dołączane do koła `nexus-releases` jako dane | krok `platforma.W06` | tak |

Zmienne: `id`, `repository`, `layer`, `kinds`, `profiles` (z `../config/repositories.toml`), `python_minor`, `requires_python`, `node_version`, `node_engines`, `pnpm_version`, `turbo_version` (z `../config/tool-versions.toml`). Pliki zarządzane szkieletem (dryf wykrywa kontrola 2): `.npmrc`, `.quality-check.toml`, `lefthook.yml`, `turbo.json`, `ruff.toml`, `eslint.rules.mjs`; `package.json` i `eslint.config.mjs` kontrola sprawdza pod kątem zadań Turborepo i reguł rozmiaru. `repository create` w istniejącym katalogu dopisuje tylko brakujące pliki, a `repository check --fix` dogrywa pliki zarządzane do repozytoriów założonych wcześniej. Wersje interpreterów sprawdza kontrola 1.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
