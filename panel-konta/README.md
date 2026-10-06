# nexus-home-app

## Cel
Nexus Home: panel konta, logowanie, plan i przełącznik aplikacji (`architektura-home.md`). Układ według zał. A.13.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `app.manifest.json` | wpis rejestru aplikacji Nexus Home | krok `home.01` | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | krok `home.01` | tak |
| `pyproject.toml, uv.lock` | obszar roboczy uv, ustawienia mypy i pytest | krok `home.01` | tak |
| `package.json, pnpm-workspace.yaml, pnpm-lock.yaml, turbo.json` | obszar roboczy pnpm i zadania Turborepo | krok `home.01` | tak |
| `nexus-release.toml, .bramka.toml, lefthook.yml, ruff.toml, eslint.config.mjs, eslint.rules.mjs, tsconfig.base.json` | pliki narzędzi i bramki (część zarządzana szkieletem repozytorium) | krok `home.01` | tak |
| `.github/` | przepływy bramki | krok `home.01` | tak |
| `.python-version, .nvmrc, .npmrc` | wersje narzędzi i rejestr pakietów | krok `home.01` | tak |
| `apps/` | programy wdrażane: web (interfejs), api (serwer), worker (prace w tle) | kroki `home.*` | tak |
| `packages/` | biblioteki repozytorium | kroki `home.*` | tak |
| `openapi/` | opis API generowany z kodu | kroki `home.*` | tak |
| `contracts/` | zdarzenia i oczekiwania wobec innych aplikacji | kroki `home.*` | tak |
| `migrations/` | migracje bazy | kroki `home.*` | tak |
| `config/` | dane deklaratywne bez kodu | kroki `home.*` | tak |
| `tests/` | testy przekrojowe: contract, e2e, integration, vectors, visual | kroki `home.*` | tak |
| `tools/` | skrypty budowy i pakowania | kroki `home.*` | tak |
| `deploy/` | szablony jednostek i wpis rejestru składników | kroki `home.*` | tak |
| `docs/` | decyzje, pomoc, runbooki | kroki `home.*` | tak |

## Sprzątanie
Zawartość zarządzana przez git.
