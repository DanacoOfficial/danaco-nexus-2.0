# nexus-design

System projektowy: tokeny, komponenty, powłoka aplikacji, znaki. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-design` (kopia w `repozytorium/nexus-design`).

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-design.md` i kroków planu `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-design.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”): `apps/` (dokumentacja Storybook i galeria), `packages/` (biblioteki), `contracts/` (kopie kontraktów), `extensions/`, `tests/`, `tools/` (codemody), `deploy/`. Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej kontroli jakości (rozstrzygnięcie „Wydanie całej aplikacji” z `architektura-nexus.md`: jednostką wydania jest aplikacja z jednym repozytorium wewnętrznym `kod/`); pliki ≤ 400 linii; ekrany z kontrolą jakości „działa i wygląda” (kontrola `ekrany`: przejście ekranów i działań, zrzuty ze wzorcem, konsola i odpowiedzi HTTP).

## Narzędzia
Obszar roboczy pnpm (`pnpm-workspace.yaml`), Node z `.nvmrc`, TypeScript, ESLint, Prettier i Vitest z progiem pokrycia 90%. Polecenia w korzeniu: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm test`, `pnpm build`. Wersje pakietów (`version` w `package.json`) podnosi krok zmieniający pakiet. Deklaracja składnika (rodzaj `package`, kontrakt `design.shell`) jest w `nexus-release.toml`.

## Kto korzysta
Wszystkie aplikacje Nexus 2.0 (pakiety `@nexus/*`), zespół budowy (kroki `design.*`), potok wydań.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | szkielet repozytorium i kroki planu | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium i kroki planu | tak |
| `.npmrc` | rejestr pakietów `@nexus` | szkielet repozytorium i kroki planu | tak |
| `.nvmrc` | wersja Node | szkielet repozytorium i kroki planu | tak |
| `.prettierignore` | pliki pomijane przez Prettier | szkielet repozytorium i kroki planu | tak |
| `.prettierrc.json` | ustawienia Prettier | szkielet repozytorium i kroki planu | tak |
| `README.md` | opis katalogu | szkielet repozytorium i kroki planu | tak |
| `apps/` | programy (osobno budowane i wdrażane) | szkielet repozytorium i kroki planu | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | szkielet repozytorium i kroki planu | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | szkielet repozytorium i kroki planu | tak |
| `eslint.config.mjs` | konfiguracja ESLint | szkielet repozytorium i kroki planu | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (załącznik „Układ repozytorium i struktura kodu” architektury Nexus), zarządzane szablonem | szkielet repozytorium i kroki planu | tak |
| `extensions/` | deklaracja punktów rozszerzeń Premium | szkielet repozytorium i kroki planu | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | szkielet repozytorium i kroki planu | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | szkielet repozytorium i kroki planu | tak |
| `package.json` | obszar roboczy pnpm i skrypty | szkielet repozytorium i kroki planu | tak |
| `packages/` | biblioteki obszaru roboczego | szkielet repozytorium i kroki planu | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | szkielet repozytorium i kroki planu | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | szkielet repozytorium i kroki planu | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium i kroki planu | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | szkielet repozytorium i kroki planu | tak |
| `tsconfig.base.json` | wspólne ustawienia TypeScriptu | szkielet repozytorium i kroki planu | tak |
| `tsconfig.json` | projekt TypeScriptu korzenia | szkielet repozytorium i kroki planu | tak |
| `turbo.json` | zadania Turborepo | szkielet repozytorium i kroki planu | tak |
| `vitest.config.ts` | ustawienia Vitest | szkielet repozytorium i kroki planu | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
