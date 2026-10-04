# nexus-ai

Nexus AI: czat, głos, analiza plików, OCR, tłumaczenie. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `premium/ai/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/architektura-ai.md` i kroków planu `/danaco/nexus/materialy/nexus-2/plan-wykonawczy-ai.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.
