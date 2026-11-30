<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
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
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/components/` | komponenty, po jednym pliku na rodzinę | danaco-official | tak |
| `src/hooks/` | `useReducedMotion`, `useReveal`, `useDialogElement` | danaco-official | tak |
| `src/types.ts` | typy wspólne, `cx`, skróty klawiszowe | danaco-official | tak |
| `src/index.ts` | publiczny interfejs pakietu | danaco-official | tak |
| `scripts/emit-styles.ts` | zapisuje `dist/styles.css` z `@nexus/design-styles` | danaco-official | tak |
| `tests/` | testy jednostkowe (Vitest, happy-dom) | danaco-official | tak |

## Sprzątanie
`dist/` powstaje z budowy i nie wchodzi do repozytorium.
