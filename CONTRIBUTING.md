<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           CONTRIBUTING.md -->
<!-- Responsibility:   Documents CONTRIBUTING.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Zasady pracy w repozytorium

Repozytorium działa w dowolnym środowisku: nie zawiera ścieżek ani nazw żadnego serwera. Konfiguracja zależna od
środowiska przychodzi ze zmiennych środowiska opisanych w `.env.example`.

## Gałęzie i zmiany
- `main` jest gałęzią chronioną; zmiany trafiają przez pull request.
- Nazwa gałęzi: `<typ>/<opis>`, typ jak w commitach (na przykład `feat/account-panel-login`).
- Komunikaty commitów według Conventional Commits: `<typ>(<zakres>): <opis>` (typy `feat`, `fix`, `docs`, `style`,
  `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`), opis w trybie rozkazującym, małymi literami, bez kropki.
- Zakres commitu to nazwa składnika, na przykład `services/billing-api` zapisane jako `billing-api`.
- Każda zmiana widoczna dla użytkowników trafia do `CHANGELOG.md` w sekcji `Niewydane`.

## Układ repozytorium
- `apps/<aplikacja>/` — aplikacje użytkownika; każda ma własne `src/`, `tests/`, `README.md` i konfigurację budowy.
- `services/<usługa>/` — usługi serwerowe (API, worker) z własnymi zależnościami i instrukcją uruchomienia.
- `packages/<pakiet>/` — kod używany przez co najmniej dwa składniki; kod jednego składnika zostaje w tym składniku.
- `contracts/` — schematy i przykładowe komunikaty; jedno źródło prawdy komunikacji między składnikami.
- `databases/migrations/` — migracje baz, osobny katalog dla każdej bazy.
- `tests/` — testy przekrojowe (`integration/`, `e2e/`, `security/`, `performance/`); testy jednostkowe leżą w `tests/` składnika.
- `docs/`, `design/`, `deploy/`, `tools/` — dokumentacja, znak i makiety, przepisy budowy, narzędzia.

Zależności: aplikacja nie importuje innej aplikacji ani usługi; usługa nie importuje aplikacji; pakiet nie importuje
aplikacji ani usługi; komunikacja aplikacji z usługą przechodzi przez typy z `contracts/`.

## Nazwy
Identyfikatory (katalogi, pliki, kod, konfiguracja, zmienne środowiska, flagi, trasy, pola, typy komunikatów, kody błędów,
nazwy baz, klasy, id i atrybuty `data-`) są angielskie. Komentarze, dokumentacja i teksty interfejsu są po polsku.
Wiążący słownik nazw: `docs/architecture/naming-glossary.md`.

## Środowisko i kontrole
```sh
git config core.hooksPath .githooks   # hooki pre-commit i pre-push
bash tools/run-tests.sh               # testy wszystkich składników
bash tools/run-tests.sh <składnik>    # testy jednego składnika, na przykład services/billing-api
gitleaks git --redact --no-banner .   # skan sekretów
```

Hak `pre-commit` sprawdza białe znaki, wykonuje analizę statyczną zmienionych plików (ruff, shellcheck) i skanuje
zindeksowane zmiany programem gitleaks. Hak `pre-push` odrzuca push do `main` i nadpisanie historii oraz uruchamia
gitleaks i testy szybkie.

Akcje GitHub są w tym repozytorium wyłączone: wszystkie kontrole wykonują lokalnie hooki `pre-commit` i `pre-push` (bez `--no-verify`) oraz `tools/run-tests.sh`.

## Zmiany kontraktów i migracji
Zmiana w `contracts/` wymaga wygenerowania plików pochodnych (`tools/`) i zaktualizowania testów kontraktów.
Migracja jest zgodna ze starą i nową wersją kodu; migracja nieodwracalna wymaga procedury w `docs/runbooks/`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
