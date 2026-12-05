<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/schemas/design/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Kontrakty powłoki nawigacji (design)

## Cel
Schematy, na których opiera się powłoka `@nexus/design-shell`: `ShellContext` v1, deklaracja punktów rozszerzeń Premium i katalog problemów RFC 9457. Galeria i testy walidują nimi odpowiedzi atrapy BFF.

## Zawartość
| Plik | Rola |
|---|---|
| `shell-context.schema.json` | schemat `ShellContext` v1 (JSON Schema 2020-12) |
| `premium-extensions.schema.json` | schemat pliku `extensions/premium.json` aplikacji (w galerii: `apps/design-gallery/extensions/premium.json`) |
| `problems.json` | katalog typów problemów (`premium-required`, `plan-limit-exceeded`, …) |

Pliki wzorcowe kontekstu leżą w `contracts/fixtures/design/shell-context/valid/` i `invalid/`.

## Walidacja
`pnpm exec vitest run --config tools/design-config/vitest.config.ts tests/integration/design` sprawdza, że pliki `valid/` przechodzą, a `invalid/` są odrzucane.

## Uwagi
Pliki są identyczne z kopiami w `contracts/schemas/` (do czasu wskazania jednego źródła prawdy przez prowadzącego kontrakty); nie formatuje się ich Prettierem.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
