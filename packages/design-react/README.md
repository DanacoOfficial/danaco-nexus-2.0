<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-react/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-react

## Cel
Komponenty React 19 Nexusa na stylach `@nexus/design-styles` i ikonach `@nexus/design-icons`. Scala 26 komponentów Nexus AI z komponentami Nexus One według tabeli „Komponenty (wspólne API React i Lit)” architektury design.

## Kto korzysta
Aplikacje przeglądarkowe Nexusa, `@nexus/design-shell`, galeria i dokumentacja repozytorium.

## Użycie
```tsx
import "@nexus/design-tokens/css/tokens.css";
import "@nexus/design-react/styles.css";
import { Button, TextField, ToastProvider } from "@nexus/design-react";
```
- Pola przyjmują wartość i `onChange(value)`; natywne atrybuty (`autoComplete`, `inputMode`, `enterKeyHint`) trafiają do `<input>` w drzewie światła.
- `PasswordField` ma przycisk „Pokaż hasło” i nie blokuje wklejania; `OneTimeCodeField` przyjmuje same cyfry.
- Okna (`Dialog`, `Sheet`, `CommandPalette`) działają na natywnym `<dialog>`.
- Ograniczony ruch: `useReducedMotion` uwzględnia `data-reduced-motion` na elemencie głównym przed ustawieniem systemu.
- Komponenty ekranów logowania (`@nexus/design-react/auth`) dodaje krok „komponenty ekranów logowania i MFA”.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `src/components/` | komponenty, po jednym pliku na rodzinę |
| `src/hooks/` | `useReducedMotion`, `useReveal`, `useDialogElement` |
| `src/types.ts` | typy wspólne, `cx`, skróty klawiszowe |
| `src/index.ts` | publiczny interfejs pakietu |
| `scripts/emit-styles.ts` | zapisuje `dist/styles.css` z `@nexus/design-styles` |
| `tests/` | testy jednostkowe (Vitest, happy-dom) |

## Sprzątanie
`dist/` powstaje z budowy i nie wchodzi do repozytorium.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-react run build` — `tsc -p tsconfig.build.json && node scripts/emit-styles.ts`
- `pnpm --filter @nexus/design-react run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
