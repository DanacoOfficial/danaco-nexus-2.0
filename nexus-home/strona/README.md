# nexus-home/strona

Witryna produktu (Astro): strony, cennik, pomoc. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-home` (kopia w `repozytorium/nexus-home`).

## Cel
Kod składnika według architektury `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/architektura-witryna.md` i kroków planu `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/plan-wykonawczy-witryna.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `contracts/` (kontrakty), `tests/` (testy), `tools/` (narzędzia), `deploy/` (wdrożenie). Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej bramce (rozstrzygnięcie 29); pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.
