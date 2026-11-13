# nexus-chat

## Cel
Nexus Chat: rozmowy, grupy i przekaz plików (aplikacja Free, bez AI). Repozytorium składnika `chat` ekosystemu Nexus 2.0 (warstwa `free`), repozytorium wewnętrzne `kod/` elementu `nexus-chat` (kopia w `repozytorium/nexus-chat`). Układ katalogów i pliki narzędzi pochodzą ze szkieletu `repozytorium/wydania/repository-template`; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `apps/` | osobno budowane programy (`api`, `web`) | kroki planu | tak |
| `packages/` | biblioteki (`chat-protocol`) | kroki planu | tak |
| `openapi/` | opis API generowany z kodu | szkielet repozytorium | tak |
| `contracts/` | kontrakty własne składnika | szkielet repozytorium | tak |
| `migrations/` | migracje baz | szkielet repozytorium | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium (`premium.json`) | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `config/` | dane deklaratywne | szkielet repozytorium | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium | tak |
| `tools/` | skrypty deweloperskie i budowy | szkielet repozytorium | tak |
| `deploy/` | szablony jednostek | szkielet repozytorium | tak |
| `docs/` | dokumentacja | szkielet repozytorium | tak |
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile kontroli jakości | szkielet repozytorium | tak |
| `app.manifest.json` | wpis składnika w rejestrze aplikacji (załącznik „Rejestr aplikacji” architektury) | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `package.json`, `pnpm-workspace.yaml`, `turbo.json` | obszar roboczy pakietów JavaScript i zadania Turborepo | szkielet repozytorium | tak |
| `pyproject.toml`, `uv.lock`, `ruff.toml` | obszar roboczy `uv`, blokada zależności i reguły ruff | szkielet repozytorium | tak |
| `pnpm-lock.yaml` | blokada zależności JavaScript | szkielet repozytorium | tak |
| `eslint.config.mjs`, `eslint.rules.mjs` | konfiguracja ESLint i reguły rozmiaru kodu | szkielet repozytorium | tak |
| `.quality-check.toml`, `lefthook.yml` | konfiguracja szybkiej kontroli jakości (`danaco-quality-check`) i haków git | szkielet repozytorium | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpreterów i rejestr pakietów `@nexus` | szkielet repozytorium | tak |
| `vitest.config.ts` | zakres testów i pokrycia vitest | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu. Przepływy GitHub Actions nie są częścią repozytorium: kontrola jakości działa na serwerze.
