<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/strona

Witryna produktu (Astro): strony, cennik, pomoc. Składnik ekosystemu Nexus 2.0: katalog `nexus-home` repozytorium `danaco-nexus-2.0`.

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-witryna.md`; plan wykonawczy: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-witryna.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu”): `apps/` (programy), `contracts/` (kontrakty), `tests/` (testy), `tools/` (narzędzia), `deploy/` (wdrożenie).

## Zasady
Zmiany trafiają do `main` po zielonej kontroli jakości; jednostką wydania jest cała aplikacja; pliki ≤ 400 linii; ekrany z kontrolą jakości „Działa i wygląda”.

## Kto korzysta
Zespół budowy Nexus 2.0, potok wydań `nexus-releases`, Nexus Home (wejście ze strony).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |
| `.npmrc` | rejestr pakietów `@nexus` | danaco-official | tak |
| `.nvmrc` | wersja Node | danaco-official | tak |
| `README.md` | opis katalogu | danaco-official | tak |
| `apps/` | programy (osobno budowane i wdrażane) | danaco-official | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | danaco-official | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | danaco-official | tak |
| `eslint.config.mjs` | konfiguracja ESLint | danaco-official | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | danaco-official | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | danaco-official | tak |
| `package.json` | obszar roboczy pnpm i skrypty | danaco-official | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | danaco-official | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | danaco-official | tak |
| `tests/` | testy przekrojowe | danaco-official | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | danaco-official | tak |
| `turbo.json` | zadania Turborepo | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
