<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-shell/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-shell

## Cel
Powłoka nawigacji Nexusa: pasek górny wspólny dla Nexus Home i każdej aplikacji, w React (`<NexusShell>`) i w Lit (`<nexus-shell>`), ze wspólną logiką w `core`. Zawiera też stosowanie motywu (`theme`), banery planu, slot punktów rozszerzeń Premium i panel wyników działania. Kontrakt według architektury design, rozdziałów „Powłoka nawigacji — kontrakt”, „Punkt rozszerzenia Agenta Nexus w pasku powłoki”, „Zachowanie offline i przy błędzie” oraz „Model danych”.

## Kto korzysta
Każda aplikacja przeglądarkowa Nexusa z powłoką (przez podścieżki `/react` albo `/element`), `@nexus/preferences-client` (import `/theme`), galeria repozytorium.

## Użycie
```tsx
import { createShellDataSource } from "@nexus/design-shell/core";
import { NexusShell } from "@nexus/design-shell/react";

<NexusShell currentApp="mail" dataSource={createShellDataSource({ currentApp: "mail" })} />;
```
- Źródło danych pobiera `GET /api/<id>/v1/shell/context` z własnego pochodzenia; powłoka nie widzi tokenów.
- Skrypt `@nexus/design-shell/theme-boot.js` dołącza się jako zewnętrzny plik przed pierwszym malowaniem.
- Teksty widoczne dla użytkownika leżą wyłącznie w `src/messages/pl.ts`.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `src/core/` | źródło danych, pamięć podręczna, problemy RFC 9457, widok paska, widoczność punktów, lejek zaślepki, wykonanie działań, strumień wyników |
| `src/theme/` | `applyTheme`, `resolveTheme`, `applyReducedMotion`, nasłuch motywu systemu |
| `src/theme-boot.js` | skrypt motywu przed pierwszym malowaniem (kopiowany do `dist/`) |
| `src/messages/pl.ts` | słownik tekstów powłoki |
| `src/react/` | `NexusShell`, banery, `ExtensionSlot`, `ExtensionResultPanel` |
| `src/element/` | `<nexus-shell>` i elementy `nx-*` powłoki |
| `scripts/` | kopiowanie skryptu motywu, kontrola rozmiaru CSS tokenów |
| `.size-limit.json` | progi rozmiaru z rozdziału „Bezpieczeństwo i limity” architektury design (`pnpm size`) |
| `tests/` | testy jednostkowe (Vitest, happy-dom) |

## Sprzątanie
`dist/` powstaje z `pnpm build` i nie trafia do repozytorium.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-shell run build` — `tsc -p tsconfig.build.json && node scripts/sync-theme-boot.ts`
- `pnpm --filter @nexus/design-shell run typecheck` — `tsc -p tsconfig.json --noEmit`
- `pnpm --filter @nexus/design-shell run size` — `size-limit && node scripts/check-css-size.ts`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
