# nexus-home/panel-konta

## Cel
Nexus Home: panel konta, logowanie, plan i przełącznik aplikacji (`architektura-home.md`). Układ według załącznika „Układ repozytorium i struktura kodu” (architektura-nexus.md).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `app.manifest.json` | wpis rejestru aplikacji Nexus Home | krok „Szkielet repozytorium nexus-home” | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | krok „Szkielet repozytorium nexus-home” | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy uv, ustawienia mypy i pytest | krok „Szkielet repozytorium nexus-home” | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `turbo.json` | obszar roboczy pnpm i zadania Turborepo | krok „Szkielet repozytorium nexus-home” | tak |
| `nexus-release.toml`, `.quality-check.toml`, `lefthook.yml`, `ruff.toml`, `eslint.config.mjs`, `eslint.rules.mjs`, `tsconfig.base.json`, `tsconfig.json`, `vitest.config.ts` | pliki narzędzi, kontroli jakości, TypeScriptu i testów (część zarządzana szkieletem repozytorium) | krok „Szkielet repozytorium nexus-home” | tak |
| `.python-version`, `.nvmrc`, `.npmrc`, `.gitignore` | wersje narzędzi, rejestr pakietów i pliki pomijane przez git | krok „Szkielet repozytorium nexus-home” | tak |
| `apps/` | programy wdrażane: web (interfejs), api (serwer), worker (prace w tle) | kroki planu Nexus Home | tak |
| `packages/` | biblioteki repozytorium | kroki planu Nexus Home | tak |
| `openapi/` | opis API generowany z kodu | kroki planu Nexus Home | tak |
| `contracts/` | zdarzenia i oczekiwania wobec innych aplikacji | kroki planu Nexus Home | tak |
| `migrations/` | migracje bazy | kroki planu Nexus Home | tak |
| `tests/` | testy przekrojowe: contract, e2e, integration, vectors, visual | kroki planu Nexus Home | tak |
| `tools/` | skrypty budowy i pakowania | kroki planu Nexus Home | tak |
| `deploy/` | szablony jednostek i wpis rejestru składników | kroki planu Nexus Home | tak |

## Sprzątanie
Zawartość zarządzana przez git.
