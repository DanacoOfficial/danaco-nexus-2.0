<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-lit/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-lit

## Cel
Elementy `nx-*` (Lit 3) o tych samych nazwach, właściwościach i stanach co komponenty `@nexus/design-react`, na wspólnych stylach `@nexus/design-styles`. Pakiet ma dwa pliki wyjściowe: `dist/index.js` (ESM, `lit` jako zależność) oraz `dist/webui/nexus-lit.webui.js` (jeden plik, w którym Lit jest importem zewnętrznym `//resources/lit/v3_0/lit.rollup.js` z WebUI Chromium).

## Kto korzysta
WebUI Nexus One (Chromium), interfejsy bez React, `@nexus/design-shell` (podścieżka `/element`).

## Użycie
```ts
import "@nexus/design-tokens/css/tokens.css";
import "@nexus/design-lit"; // rejestruje elementy nx-*
```
```html
<nx-button variant="primary" icon-start="plus">Dodaj</nx-button>
<nx-text-field label="E-mail" type="email" autocomplete="username"></nx-text-field>
```
- Elementy rysują znaczniki z klasami `.nx-*` w drzewie światła (bez Shadow DOM): natywne pola są widoczne dla menedżerów haseł, a `for` i `aria-*` działają między elementami. Arkusze trafiają do `document.adoptedStyleSheets` (w cieniu: do jego korzenia) i nie wymagają `unsafe-inline`; wartości dynamiczne ustawiane są przez CSSOM, nie atrybutem `style`.
- Treść zapisana w znaczniku jest zbierana przy pierwszym podłączeniu i wstawiana w miejsce gniazda (nazwane przez atrybut `slot`). Późniejsze podmiany treści przez `textContent` nie są obsługiwane; treść zmienia się przez szablon Lit albo właściwości.
- Odpowiednikiem `onChange(value)` jest zdarzenie `nx-change` z `detail`; zdarzenia `nx-*` są anulowalne: bez `preventDefault()` element sam przyjmuje nową wartość (tryb niesterowany), z nim wartość ustawia aplikacja (tryb sterowany). Zapis asynchroniczny (przełącznik, potwierdzenie okna) zgłasza się przez `detail.waitUntil(obietnica)`.
- Dane złożone (`items`, `options`, `columns`, `rows`, `run`, `toasts`) są właściwościami, nie atrybutami. Ikony podaje się nazwą z `@nexus/design-icons` (`icon-start="plus"`) albo dowolną treścią.
- `title` z React nazywa się `heading` (atrybut `title` jest natywnym dymkiem przeglądarki).
- Wariant `webui` używa wyłącznie eksportów Lit dostępnych w Chromium (`LitElement`, `html`, `css`, `nothing`, `render`, `directive`, `AsyncDirective`, `PartType`, `repeat`); test kontroluje, że plik nie zawiera kodu Lit (`ReactiveElement` = 0).
- Parytet z React kontroluje test na podstawie `src/components.ts`: komponent React bez elementu (`ErrorBoundary`, `ToastProvider`) ma wpis z uzasadnieniem.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `src/base/` | klasa `NxElement`, style współdzielone, dyrektywa `inlineStyle`, ruch, pomocniki szablonów, okno modalne |
| `src/elements/` | elementy `nx-*`, po jednym pliku na rodzinę |
| `src/components.ts` | wykaz parytetu z `@nexus/design-react` |
| `src/index.ts` | publiczny interfejs pakietu i rejestracja elementów |
| `scripts/webui-bundle.ts` | budowa pliku `webui` z Lit jako importem zewnętrznym |
| `scripts/build-webui.ts` | zapisuje `dist/webui/nexus-lit.webui.js` i sprawdza brak kodu Lit |
| `tests/` | testy jednostkowe (Vitest, happy-dom), parytetu i pliku `webui` |

## Sprzątanie
`dist/` powstaje z budowy i nie wchodzi do repozytorium.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-lit run build` — `tsc -p tsconfig.build.json && node scripts/build-webui.ts`
- `pnpm --filter @nexus/design-lit run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
