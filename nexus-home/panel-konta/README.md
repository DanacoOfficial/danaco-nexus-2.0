# nexus-home/panel-konta

## Cel
Nexus Home: panel konta, logowanie, plan i przełącznik aplikacji (`architektura-home.md`). Układ według zał. A.13.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `app.manifest.json` | wpis rejestru aplikacji Nexus Home | krok `home.01` | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | krok `home.01` | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy uv, ustawienia mypy i pytest | krok `home.01` | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `turbo.json` | obszar roboczy pnpm i zadania Turborepo | krok `home.01` | tak |
| `nexus-release.toml`, `.quality-check.toml`, `lefthook.yml`, `ruff.toml`, `eslint.config.mjs`, `eslint.rules.mjs`, `tsconfig.base.json`, `tsconfig.json`, `vitest.config.ts` | pliki narzędzi, kontroli jakości, TypeScriptu i testów (część zarządzana szkieletem repozytorium) | krok `home.01` | tak |
| `.python-version`, `.nvmrc`, `.npmrc`, `.gitignore` | wersje narzędzi, rejestr pakietów i pliki pomijane przez git | krok `home.01` | tak |
| `apps/` | programy wdrażane: web (interfejs), api (serwer), worker (prace w tle) | kroki `home.*` | tak |
| `packages/` | biblioteki repozytorium | kroki `home.*` | tak |
| `openapi/` | opis API generowany z kodu | kroki `home.*` | tak |
| `contracts/` | zdarzenia i oczekiwania wobec innych aplikacji | kroki `home.*` | tak |
| `migrations/` | migracje bazy | kroki `home.*` | tak |
| `tests/` | testy przekrojowe: contract, e2e, integration, vectors, visual | kroki `home.*` | tak |
| `tools/` | skrypty budowy i pakowania | kroki `home.*` | tak |
| `deploy/` | szablony jednostek i wpis rejestru składników | kroki `home.*` | tak |

## Sprzątanie
Zawartość zarządzana przez git.
