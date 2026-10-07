# nexus-design

System projektowy: tokeny, komponenty, powłoka aplikacji, znaki. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-design` (kopia w `repozytorium/nexus-design`).

## Cel
Kod składnika według architektury `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/architektura-design.md` i kroków planu `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/plan-wykonawczy-design.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (dokumentacja Storybook i galeria), `packages/` (biblioteki), `contracts/` (kopie kontraktów), `extensions/`, `tests/`, `tools/` (codemody), `deploy/`. Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej bramce (rozstrzygnięcie 29); pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Narzędzia
Obszar roboczy pnpm (`pnpm-workspace.yaml`), Node z `.nvmrc`, TypeScript, ESLint, Prettier i Vitest z progiem pokrycia 90%. Polecenia w korzeniu: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm test`, `pnpm build`. Wersje pakietów (`version` w `package.json`) podnosi krok zmieniający pakiet. Deklaracja składnika (rodzaj `package`, kontrakt `design.shell`) jest w `nexus-release.toml`.
