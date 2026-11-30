<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai

Nexus AI: czat, agent, pamięć, przestrzeń robocza, budowa stron, grafika, wideo i dźwięk (moduły niżej). Składnik ekosystemu Nexus 2.0: katalog `nexus-ai` repozytorium `danaco-nexus-2.0`.

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-ai.md`; plan wykonawczy: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-ai.md`.

## Układ
Model Vercel/Turborepo (`dokumentacja/architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `contracts/`, `migrations/`, `extensions/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`.

## Zasady
Zmiany trafiają do `main` po zielonej kontroli jakości; jednostką wydania jest cała aplikacja `nexus-ai`; pliki ≤ 400 linii; ekrany z kontrolą jakości „działa i wygląda” (kontrola `ekrany`: przejście ekranów i działań, zrzuty ze wzorcem, konsola i odpowiedzi HTTP).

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

## Kontrola jakości
Kontrola jakości: `nexus-releases gate` z katalogu `wydania` repozytorium (ruff, mypy, vulture, pytest z pokryciem, eslint, tsc, vitest, gitleaks, osv-scanner i pozostałe kontrole). Zależności: `UV_PROJECT_ENVIRONMENT=<katalog> uv sync --python 3.12`, `pnpm install --frozen-lockfile`; `node_modules/.bin` i bin środowiska Pythona w `PATH`.

## Pliki korzenia
| Plik | Rola |
|---|---|
| `nexus-release.toml` | deklaracja składnika dla potoku |
| `pyproject.toml`, `uv.lock` | obszar roboczy `uv` (pakiety Pythona), ustawienia mypy i pytest |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `eslint.config.mjs` | obszar roboczy pakietów JavaScript i reguły ESLint |
| `vitest.config.ts` | ustawienia Vitest dla pakietów TypeScript |
| `.quality-check.toml`, `lefthook.yml`, `ruff.toml`, `turbo.json`, `eslint.rules.mjs` | ustawienia kontroli jakości, haków gita, ruff, zadań Turborepo i reguł rozmiaru (pliki zarządzane szablonem) |
| `.python-version`, `.nvmrc`, `.npmrc` | wersje interpreterów i rejestr pakietów `@nexus` |
| `.gitignore` | pliki pomijane przez git |

Polecenia lokalne w korzeniu: `uv sync --python 3.12`, `uv run ruff check .`, `uv run mypy --strict .`, `uv run pytest`, `pnpm install --frozen-lockfile`, `pnpm exec eslint . --max-warnings 0`.
