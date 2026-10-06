# nexus-platform/packages/repository-template

## Cel
Szkielet techniczny repozytoriów Nexusa: układ katalogów z załącznika A.13 architektury, pliki wersji narzędzi i deklaracja składnika. Nie zawiera kodu interfejsu ani motywów. Pliki szkieletu mają przyrostek `.tmpl` i zmienne `{%nazwa%}`; renderuje je `nexus-releases repository create`.

## Kto korzysta
Polecenia `nexus-releases repository create` i `repository check` (kontrola 2 bramki), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.W06` | tak |
| `files/` | pliki szkieletu z przyrostkiem `.tmpl`; dołączane do koła `nexus-platform` jako dane | krok `platforma.W06` | tak |

Zmienne: `id`, `repository`, `layer`, `kinds`, `profiles` (z `config/repositories.toml`), `python_minor`, `requires_python`, `node_version`, `node_engines`, `pnpm_version`, `turbo_version` (z `config/tool-versions.toml`). Pliki zarządzane szkieletem (dryf wykrywa kontrola 2): `.npmrc`, `.bramka.toml`, `lefthook.yml`, `turbo.json`, `ruff.toml`, `eslint.rules.mjs` (reguły rozmiaru kodu i granic warstw, zał. A.13); `package.json` i `eslint.config.mjs` kontrola sprawdza pod kątem zadań Turborepo i włączenia reguł rozmiaru; `repository check --fix` dogrywa te pliki do repozytoriów założonych wcześniej i usuwa przepływy GitHub Actions dawnego szkieletu (`.github/workflows/gate.yml`, `.github/workflows/main-without-pr.yml`, `.github/actionlint.yaml`). Szkielet nie zawiera przepływów GitHub Actions: GitHub służy wyłącznie jako zdalne repozytorium, bramka działa na serwerze; wersje interpreterów sprawdza kontrola 1.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
