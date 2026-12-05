<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# umowy

## Cel
Kontrakty wspólne Nexusa 2.0 (API, zdarzenia, rozszerzenia Premium, kontekst powłoki, rejestr aplikacji) oraz pakiety kontraktowe w Pythonie i TypeScripcie, z których korzystają aplikacje i platforma (`architektura-nexus.md`, załącznik „Kontrakty wspólne — treść pełna” oraz rozstrzygnięcie o układzie projektu i repozytoriów Nexus 2.0).

## Kto korzysta
Aplikacje Nexusa 2.0 (pakiety z indeksu `nexus`), platforma (`platforma`), potok wydań `nexus-releases` (kontrole jakości), budowa Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `contracts/` | schematy i przykłady kontraktów; opis w `contracts/README.md` | danaco-official | tak |
| `packages/` | pakiety kontraktowe `nexus-api-contracts`, `nexus-app-contract`, `nexus-events` (Python i TypeScript); opis w `packages/README.md` | danaco-official | tak |
| `tests/` | testy schematów i przykładów z `contracts/` | danaco-official | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów TypeScript | danaco-official | tak |
| `ruff.toml` | ustawienia ruff dla kodu Pythona w `contracts/` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Testy Pythona uruchamia projekt `services/platform-server/` (`uv run pytest`), testy TypeScript `pnpm -r test` w tym katalogu.
