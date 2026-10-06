# nexus-design

System projektowy: tokeny, komponenty, powłoka aplikacji, znaki. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `design/nexus-design/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/architektura-design.md` i kroków planu `/danaco/nexus/materialy/nexus-2/plan-wykonawczy-design.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Narzędzia
Obszar roboczy pnpm (`pnpm-workspace.yaml`), Node z `.nvmrc`, TypeScript, ESLint, Prettier i Vitest z progiem pokrycia 90%. Polecenia w korzeniu: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm test`, `pnpm build`. Przepływy: `gate.yml` i `main-without-pr.yml` pochodzą z szablonu `nexus-platform` (nie edytować ręcznie), `release.yml` podnosi wspólną wersję przez release-please (`release-please-config.json`, `.release-please-manifest.json`) bez publikacji. Deklaracja składnika (rodzaj `package`, kontrakt `design.shell`) jest w `nexus-release.toml`.
