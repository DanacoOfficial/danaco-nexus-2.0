# nexus-mobile

Aplikacja „Nexus” na Androida i iOS (Capacitor), zakup w aplikacji. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `products/native/nexus-mobile/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/rozwiazania/09-r09.md` i kroków planu `/danaco/nexus/materialy/nexus-2/rozwiazania/09-r09.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.
