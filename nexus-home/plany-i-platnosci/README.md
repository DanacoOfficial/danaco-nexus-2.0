# nexus-home/plany-i-platnosci

Płatności i uprawnienia: plany, Stripe, Google Play, App Store, kredyty, limity. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-home` (kopia w `repozytorium/nexus-home`).

## Cel
Kod składnika według architektury `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/architektura-platnosci.md` i kroków planu `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/plan-wykonawczy-platnosci.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/` (opis API), `contracts/` (kontrakty), `migrations/` (migracje), `config/` (dane deklaratywne), `tests/` (testy), `deploy/` (wdrożenie), `docs/` (dokumentacja). Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej bramce (rozstrzygnięcie 29); pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Testy
`UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-billing uv sync --python 3.12`, potem `uv run pytest` (testy PostgreSQL uruchamiają tymczasowy klaster przez `initdb` i `pg_ctl`) oraz `node --test tests/contract`. Zależność `nexus-api-contracts` pochodzi z indeksu pakietów `nexus` (`http://127.0.0.1:4874/simple/`).
