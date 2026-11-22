<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-chat

## Cel
Nexus Chat: rozmowy, grupy i przekaz plików (aplikacja Free, bez AI). Składnik `chat` ekosystemu Nexus 2.0 (warstwa `free`): katalog `nexus-chat` repozytorium `danaco-nexus-2.0`. Układ katalogów i pliki narzędzi pochodzą ze szkieletu `wydania/repository-template`; treść składnika opisuje `nexus-release.toml`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `apps/` | osobno budowane programy (`api`, `web`) | danaco-official | tak |
| `packages/` | biblioteki (`chat-protocol`) | danaco-official | tak |
| `openapi/` | opis API generowany z kodu | danaco-official | tak |
| `contracts/` | kontrakty własne składnika | danaco-official | tak |
| `migrations/` | migracje baz | danaco-official | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium (`premium.json`) | danaco-official | tak |
| `config/` | dane deklaratywne | danaco-official | tak |
| `tests/` | testy przekrojowe | danaco-official | tak |
| `tools/` | skrypty deweloperskie i budowy | danaco-official | tak |
| `deploy/` | szablony jednostek | danaco-official | tak |
| `docs/` | dokumentacja | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika: id, warstwa, rodzaje, profile kontroli jakości | danaco-official | tak |
| `app.manifest.json` | wpis składnika w rejestrze aplikacji (załącznik „Rejestr aplikacji” architektury) | danaco-official | tak |
| `package.json`, `pnpm-workspace.yaml`, `turbo.json` | obszar roboczy pakietów JavaScript i zadania Turborepo | danaco-official | tak |
| `pyproject.toml`, `uv.lock`, `ruff.toml` | obszar roboczy `uv`, blokada zależności i reguły ruff | danaco-official | tak |
| `pnpm-lock.yaml` | blokada zależności JavaScript | danaco-official | tak |
| `eslint.config.mjs`, `eslint.rules.mjs` | konfiguracja ESLint i reguły rozmiaru kodu | danaco-official | tak |
| `.quality-check.toml`, `lefthook.yml` | konfiguracja szybkiej kontroli jakości (`danaco-quality-check`) i haków git | danaco-official | tak |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpreterów i rejestr pakietów `@nexus` | danaco-official | tak |
| `vitest.config.ts` | zakres testów i pokrycia vitest | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu. Przepływy GitHub Actions nie są częścią repozytorium: kontrola jakości działa na serwerze.
