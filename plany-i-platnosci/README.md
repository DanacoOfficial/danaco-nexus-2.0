# nexus-billing

Płatności i uprawnienia: plany, Stripe, Google Play, App Store, kredyty, limity. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `platform/nexus-billing/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/architektura-platnosci.md` i kroków planu `/danaco/nexus/materialy/nexus-2/plan-wykonawczy-platnosci.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Testy
`UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-billing uv sync --python 3.12`, potem `uv run pytest` (testy PostgreSQL uruchamiają tymczasowy klaster przez `initdb` i `pg_ctl`) oraz `node --test tests/contract`. Zależność `nexus-api-contracts` pochodzi z git (`nexus-platform`, rewizja przypięta w `pyproject.toml`) do czasu uruchomienia rejestru pakietów; pobranie wymaga dostępu do GitHuba.
