<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-tokens/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-tokens

## Cel
Tokeny wizualne Nexusa w formacie W3C Design Tokens 2025 oraz generator ich wyjść: CSS (`--nx-*`), moduł JavaScript z typami, JSON z wartościami rozwiązanymi i nagłówek C++ dla Chromium. Źródłem wartości są tokeny Nexus AI (produkcja); od Nexus One przejęto mechanizmy: DTCG 2025, Style Dictionary, `data-theme`, test kontrastu i wyjście Chromium.

## Kto korzysta
Pakiety `@nexus/design-*`, interfejsy Nexusa, witryna, przeglądarka Nexus One (nagłówek Chromium), potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `README.md` | opis pakietu |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy |
| `compat/` | mapy warstw zgodności: `nexus-ai.json`, `nexus-mail.json` (stara zmienna CSS — zmienna `--nx-*`); źródło arkuszy `dist/css/compat/*.css` i narzędzi `tools/design-codemods` |
| `tokens/` | źródła tokenów DTCG: `base/`, `brand/`, `themes/` |
| `src/` | `index.ts` (motywy), `contrast.ts`, `contrast-pairs.ts`, `generator/` (Style Dictionary, formaty wyjść i warstwy zgodności `compat.ts`) |
| `scripts/build.ts` | uruchomienie generatora (`pnpm --filter @nexus/design-tokens build`) |
| `tests/` | testy: kontrast WCAG, równość ról w motywach, zgodność z Nexus AI, formaty wyjść; `fixtures/` zawiera kopię `nexus-ai/design-tokens/dist/tokens.css` z Nexusa 1.0 (repozytorium Nexus 1.0) i skróconą kopię `nexus-mail/packages/design-system/dist/css/tokens.css` (motyw jasny w całości, pozostałe motywy tylko role) |
| `dist/` | wynik budowy: `css/` (w tym `css/compat/`), `js/`, `json/`, `chromium/` oraz skompilowany `index` |

## Sprzątanie
`dist/` jest wynikiem budowy i nie trafia do gita. Reszta jest zarządzana przez git.

## Typy poza standardem DTCG
Wartości, których DTCG 2025 nie obejmuje, mają typ `string`: odstęp liter w `em`, promień ikony w `%`, styl obrysu, zakończenia linii ikon i `tabular-nums`. Skale i role są nazwane jak w Nexus AI, z przedrostkiem `--nx-`.

## Warstwy zgodności
`dist/css/compat/nexus-ai.css` i `dist/css/compat/nexus-mail.css` ładuje się po `css/tokens.css`. Każdy alias to `--stara-nazwa: var(--nx-…)` w zakresach `:root`, `[data-theme]` i selektorach starej aplikacji, więc zmienna pochodna liczy się z wartości motywu tego samego elementu. Dla Nexus AI arkusz utrzymuje też selektor `.dark` (role motywu ciemnego); dla Nexus Mail wygaszony motyw `midnight` dostaje role motywu ciemnego. Mapa `compat/nexus-mail.json` wiąże skale Nexus Mail z najbliższymi stopniami skal Nexus AI według ΔE (CIE76); tolerancje odchyleń sprawdza `tests/compat-values.test.ts`. Warstwy znikają w wersji 2.0.0.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-tokens run build` — `node scripts/build.ts && tsc -p tsconfig.build.json`
- `pnpm --filter @nexus/design-tokens run typecheck` — `tsc -p tsconfig.json --noEmit`
- `pnpm --filter @nexus/design-tokens run test` — `vitest run --config ../../tools/design-config/vitest.config.ts packages/design-tokens`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
