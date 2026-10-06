# nexus-ai

Nexus AI: czat, głos, analiza plików, OCR, tłumaczenie. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `products/apps/nexus-ai/`.

## Cel
Kod składnika według architektury `/danaco/nexus/materialy/nexus-2/architektura-ai.md` i kroków planu `/danaco/nexus/materialy/nexus-2/plan-wykonawczy-ai.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `kontrakty/`, `migracje/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Moduły
- `packages/chat/` — czat, głos, analiza plików, OCR, tłumacz
- `packages/agent/` — silnik agenta: przebiegi, zadania, piaskownica, narzędzia
- `packages/memory/` — pamięć i wiedza, zgody
- `packages/agents/` — własni agenci i automatyzacje
- `packages/workspace/` — projekty i kod
- `packages/builder/` — strony WWW i aplikacje biznesowe
- `packages/studio/` — grafika
- `packages/video/` — montaż i animacja
- `packages/audio/` — mowa, transkrypcja, dźwięk

## Bramka jakości
`make gate` uruchamia `nexus-releases gate --local` z `nexus-platform` (ruff, mypy, vulture, pytest z pokryciem, eslint, tsc, vitest, gitleaks, osv-scanner i pozostałe kontrole). Zależności: `UV_PROJECT_ENVIRONMENT=<katalog> uv sync --python 3.12`, `pnpm install --frozen-lockfile`; środowisko Pythona musi być dostępne jako `.venv` w korzeniu, a `node_modules/.bin` i `.venv/bin` w `PATH`.

## Pliki korzenia
| Plik | Rola |
|---|---|
| `nexus-release.toml` | deklaracja składnika dla potoku |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` (pakiety Pythona), ustawienia ruff, mypy i pytest |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `eslint.config.mjs` | obszar roboczy pakietów JavaScript i reguły ESLint |
| `.github/workflows/gate.yml` | bramka jakości CI (wspólny przepływ `nexus-platform`) |
| `.github/workflows/main-without-pr.yml` | sygnał commita na `main` bez scalonego PR |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpreterów i rejestr pakietów `@nexus` |

Polecenia lokalne w korzeniu: `uv sync --python 3.12`, `uv run ruff check .`, `uv run mypy --strict .`, `uv run pytest`, `pnpm install --frozen-lockfile`, `pnpm exec eslint . --max-warnings 0`.
