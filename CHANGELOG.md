<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           CHANGELOG.md -->
<!-- Responsibility:   Documents CHANGELOG.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Historia zmian

Format według Keep a Changelog. Repozytorium ma własną numerację wydań; do pierwszego wydania w nowym układzie wszystkie zmiany są w sekcji `Niewydane`.

## Niewydane

### Zmienione
- Układ repozytorium zgodny z profilem wieloskładnikowym: `apps/`, `services/`, `packages/`, `contracts/`, `databases/migrations/`, `tests/`, `docs/`, `design/`, `deploy/`, `tools/`. Dotychczasowe katalogi `nexus-<element>/`, `services/platform-server/`, `contracts/`, `dokumentacja/`, `testy-e2e/` i `wydania/` zastąpiono składnikami według funkcji; historia plików zachowana przez przeniesienia.
- Identyfikatory są angielskie: nazwy katalogów i plików, kod, klucze konfiguracji, zmienne środowiska, flagi poleceń, trasy API, pola, typy komunikatów, kody błędów, nazwy baz, klasy i atrybuty `data-`. Stare nazwy usunięto bez aliasów; wykaz zmian nazw przesyłanych między składnikami jest w opisie pull requesta.
- Jedna blokada zależności dla całego repozytorium: `pnpm-lock.yaml` (przestrzeń robocza pnpm) i `uv.lock` (przestrzeń robocza uv); każdy składnik buduje się i testuje niezależnie.

### Usunięte
- Odwołania do ścieżek, nazw hostów, kont i jednostek konkretnego serwera; konfiguracja zależna od środowiska przychodzi ze zmiennych środowiska opisanych w `.env.example`.
- Jednostki systemd, szablony stron serwera WWW, manifesty sekretów serwera i pliki przepisów potoku (`nexus-release.toml`) — należą do konfiguracji środowiska uruchomieniowego, nie do kodu produktu.
- Prywatne rejestry pakietów (indeks Pythona i rejestr npm) z plików konfiguracyjnych i blokad.

### Dodane
- `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `.editorconfig`, `.gitattributes`, `.env.example`, szablony zgłoszeń i pull requestów, `CODEOWNERS`, hooki `pre-commit` i `pre-push`, `tools/run-tests.sh`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
