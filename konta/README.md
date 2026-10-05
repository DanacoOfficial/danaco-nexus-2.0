# nexus-identity

Tożsamość: konta, logowanie OIDC, sesje, urządzenia, MFA, organizacje. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `platform/nexus-identity/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/architektura-tozsamosc.md` i kroków planu `/danaco/nexus/materialy/nexus-2/plan-wykonawczy-tozsamosc.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.
