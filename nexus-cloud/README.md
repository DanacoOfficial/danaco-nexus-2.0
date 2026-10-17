# nexus-cloud

## Cel
Nexus Cloud: pliki, udostępnianie i dysk z gośćmi (aplikacja Free, bez AI). Repozytorium składnika `cloud` ekosystemu Nexus 2.0 (warstwa `free`), repozytorium wewnętrzne `kod/` elementu `nexus-cloud` (kopia w `repozytorium/nexus-cloud`), założone ze szkieletu `nexus-releases repository create`. Układ katalogów i pliki narzędzi zarządza szkielet; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `apps/` | osobno budowane programy | szkielet repozytorium | tak |
| `packages/` | biblioteki | szkielet repozytorium | tak |
| `openapi/` | opis API generowany z kodu (`openapi.json` zaczyna się od pustych tras) | szkielet repozytorium | tak |
| `contracts/` | kontrakty własne składnika | szkielet repozytorium | tak |
| `migrations/` | migracje baz | szkielet repozytorium | tak |
| `extensions/` | punkty rozszerzeń | szkielet repozytorium | tak |
| `config/` | dane deklaratywne | szkielet repozytorium | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium | tak |
| `tools/` | skrypty deweloperskie i budowy | szkielet repozytorium | tak |
| `deploy/` | szablony jednostek | szkielet repozytorium | tak |
| `docs/` | dokumentacja | szkielet repozytorium | tak |
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile kontroli jakości | szkielet repozytorium | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów JavaScript | szkielet repozytorium | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` i źródło pakietów wewnętrznych | szkielet repozytorium | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpretera i rejestr pakietów `@nexus` | szkielet repozytorium | tak |
| `eslint.config.mjs` | podstawowa konfiguracja ESLint dla profilu `node` | szkielet repozytorium | tak |
| `.quality-check.toml`, `lefthook.yml`, `turbo.json`, `ruff.toml`, `eslint.rules.mjs` | ustawienia kontroli jakości, haków gita, zadań Turborepo, ruff i reguł rozmiaru (pliki zarządzane szablonem) | szkielet repozytorium | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium | tak |

## Sprzątanie
Zawartość zarządzana przez git.
