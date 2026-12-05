<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/billing-entitlements-ts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/entitlements

## Cel
Biblioteka TypeScript uprawnień planów Nexusa. Zawiera typy problemów `PremiumRequiredProblem` (402 `premium-required`) i `PlanLimitProblem` (429 `plan-limit-exceeded`) oraz funkcję `bannerPropsFromProblem`, jedyne miejsce mapowania problemu na dane banera (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla `architektura-design.md`”). Komponenty wizualne banerów należą do `nexus-design`; pakiet nie zależy od `@nexus/agent*` ani od przeglądarki.

## Kto korzysta
Powłoka `@nexus/design-shell`, aplikacje Nexusa i usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/problems.ts` | typy i strażniki problemów 402 i 429 | danaco-official | tak |
| `src/banner.ts` | `bannerPropsFromProblem` | danaco-official | tak |
| `src/messages.ts` | słownik tekstów banerów, nazw usług i planów | danaco-official | tak |
| `src/usage.ts` | formatowanie zużycia limitu | danaco-official | tak |
| `src/index.ts` | publiczny interfejs pakietu | danaco-official | tak |
| `tests/` | testy migawek, strażników i zależności | danaco-official | tak |
| `dist/` | wynik budowy | `pnpm build` | nie |

## Sprzątanie
Zawartość `dist/` jest ignorowana przez git i odtwarzana budową.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
