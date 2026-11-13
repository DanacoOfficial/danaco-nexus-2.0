# nexus-home/konta

## Cel
Repozytorium składnika `identity` ekosystemu Nexus (warstwa `foundation`), założone ze szkieletu `nexus-releases repository create`. Układ katalogów i pliki narzędzi zarządza szkielet; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium | tak |
| `apps/` | osobno budowane programy | szkielet repozytorium | tak |
| `packages/` | biblioteki | szkielet repozytorium | tak |
| `openapi/` | opis API generowany z kodu (`openapi.json` zaczyna się od pustych tras) | szkielet repozytorium | tak |
| `contracts/` | kontrakty własne składnika | szkielet repozytorium | tak |
| `migrations/` | migracje baz | szkielet repozytorium | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium | tak |
| `tools/` | skrypty deweloperskie i budowy | szkielet repozytorium | tak |
| `deploy/` | szablony jednostek | szkielet repozytorium | tak |
| `docs/` | dokumentacja | szkielet repozytorium | tak |
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile kontroli jakości (bez `node` do czasu pakietu `@nexus/identity-client`, krok „Pakiety klienckie nexus-identity-client” planu usługi kont), budowa, test dymny i migracje | szkielet repozytorium | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów JavaScript | szkielet repozytorium | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` i źródło pakietów wewnętrznych | szkielet repozytorium | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpretera i rejestr pakietów `@nexus` | szkielet repozytorium | tak |
| `eslint.config.mjs` | podstawowa konfiguracja ESLint dla profilu `node` | szkielet repozytorium | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium | tak |
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości (`danaco-quality-check`) | krok „Szkielet repozytorium nexus-identity” | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), plik zarządzany szkieletem | szkielet repozytorium | tak |
| `lefthook.yml` | haki git: kontrole przed zatwierdzeniem | szkielet repozytorium | tak |
| `ruff.toml` | konfiguracja ruff (lint i formatowanie Pythona) | szkielet repozytorium | tak |
| `turbo.json` | zadania Turborepo obszaru roboczego | szkielet repozytorium | tak |

## Sprzątanie
Zawartość zarządzana przez git.
