# nexus-identity

## Cel
Repozytorium składnika `identity` ekosystemu Nexus (warstwa `foundation`), założone ze szkieletu `nexus-releases repository create`. Układ katalogów, przepływy i pliki narzędzi zarządza szkielet; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok `nexus-platform`, właściciel.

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
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile bramki (bez `node` do czasu pakietu `@nexus/identity-client`, `tozsamosc.07`), budowa, test dymny i migracje | szkielet repozytorium | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów JavaScript | szkielet repozytorium | tak |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` i źródło pakietów wewnętrznych | szkielet repozytorium | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpretera i rejestr pakietów `@nexus` | szkielet repozytorium | tak |
| `eslint.config.mjs` | podstawowa konfiguracja ESLint dla profilu `node` | szkielet repozytorium | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium | tak |
| `.bramka.toml` | konfiguracja lokalnej bramki jakości (`bramka`) | krok `tozsamosc.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git.
