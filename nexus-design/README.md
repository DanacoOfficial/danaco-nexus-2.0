<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-design

System projektowy: tokeny, komponenty, powłoka aplikacji, znaki. Składnik ekosystemu Nexus 2.0: katalog `nexus-design` repozytorium `danaco-nexus-2.0`.

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-design.md`; plan wykonawczy: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-design.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”): `apps/` (dokumentacja Storybook i galeria), `packages/` (biblioteki), `contracts/` (kopie kontraktów), `extensions/`, `tests/`, `tools/` (codemody), `deploy/`.

## Zasady
Zmiany trafiają do `main` po zielonej kontroli jakości; jednostką wydania jest cała aplikacja; pliki ≤ 400 linii; ekrany z kontrolą jakości „działa i wygląda” (kontrola `ekrany`: przejście ekranów i działań, zrzuty ze wzorcem, konsola i odpowiedzi HTTP).

## Narzędzia
Obszar roboczy pnpm (`pnpm-workspace.yaml`), Node z `.nvmrc`, TypeScript, ESLint, Prettier i Vitest z progiem pokrycia 90%. Polecenia w korzeniu: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm test`, `pnpm build`. Wersje pakietów (`version` w `package.json`) podnosi zmiana pakietu. Deklaracja składnika (rodzaj `package`, kontrakt `design.shell`) jest w `nexus-release.toml`.

## Kto korzysta
Wszystkie aplikacje Nexus 2.0 (pakiety `@nexus/*`), zespół budowy, potok wydań.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | danaco-official | tak |
| `.gitignore` | pliki pomijane przez git | danaco-official | tak |
| `.npmrc` | rejestr pakietów `@nexus` | danaco-official | tak |
| `.nvmrc` | wersja Node | danaco-official | tak |
| `.prettierignore` | pliki pomijane przez Prettier | danaco-official | tak |
| `.prettierrc.json` | ustawienia Prettier | danaco-official | tak |
| `README.md` | opis katalogu | danaco-official | tak |
| `apps/` | programy (osobno budowane i wdrażane) | danaco-official | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | danaco-official | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | danaco-official | tak |
| `eslint.config.mjs` | konfiguracja ESLint | danaco-official | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (załącznik „Układ repozytorium i struktura kodu” architektury Nexus), zarządzane szablonem | danaco-official | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | danaco-official | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | danaco-official | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | danaco-official | tak |
| `package.json` | obszar roboczy pnpm i skrypty | danaco-official | tak |
| `packages/` | biblioteki obszaru roboczego | danaco-official | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | danaco-official | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | danaco-official | tak |
| `tests/` | testy przekrojowe | danaco-official | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | danaco-official | tak |
| `tsconfig.base.json` | wspólne ustawienia TypeScriptu | danaco-official | tak |
| `tsconfig.json` | projekt TypeScriptu korzenia | danaco-official | tak |
| `turbo.json` | zadania Turborepo | danaco-official | tak |
| `vitest.config.ts` | ustawienia Vitest | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
