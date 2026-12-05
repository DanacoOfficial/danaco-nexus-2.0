<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/app-contract-ts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/app-contract (TypeScript)

## Cel
Strażnik wyjścia HTTP (serwerowa warstwa ochrony „Free bez AI” kontraktu aplikacji Free, dokument „Wspólne dane i synchronizacja”, rozdział „Pięć warstw ochrony „Free bez AI””) dla `undici` i globalnego `fetch`: żądanie serwera aplikacji Free do hosta lub trasy usługi Premium z `premium-targets.json` jest zliczane w `nexus_app_contract_egress_violations_total` i, zależnie od `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD` (`off`, `warn`, `fail`), zapisywane jako ostrzeżenie albo kończy się wyjątkiem `PremiumEgressViolation`.

Podścieżka `@nexus/app-contract/testing` (krok testów kontraktowych slotu rozszerzeń) zawiera testy kontraktowe slotu punktów rozszerzeń (`ExtensionSlot`, `nx-extension-slot`): zestaw `defineSlotContract` uruchamia opisane w `platforma/docs/extension-slot-spec.md` zachowania na dowolnej implementacji podłączonej przez adapter `SlotHarness`.

## Kto korzysta
Serwery aplikacji Free i `nexus-home` (wywołanie `activateEgressGuard` przy starcie), potok wydań `nexus-releases`; adaptery slotu React i Lit w `nexus-design` (plan design).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i budowa | danaco-official | tak |
| `src/premium/` | tryb, dopasowanie celów, strażnik i licznik, wpięcie w `undici` i `fetch`, aktywacja | danaco-official | tak |
| `src/contracts-data.ts` | odczyt schematów z `contracts/` albo z `data/` zbudowanego pakietu | danaco-official | tak |
| `src/testing/` | specyfikacja wykonywalna (`slot-spec.ts`), adapter `SlotHarness`, rejestrator sieci, scenariusze z plików wzorcowych, sprawdzenia trybów hidden, teaser i aktywnego, powiązanie z vitest | danaco-official | tak |
| `scripts/sync-contracts.mjs` | kopiuje schemat listy celów do `data/` przy budowie | danaco-official | tak |
| `test/` | testy jednostkowe, testy na lokalnym serwerze odbiorczym, implementacja odniesienia slotu w jsdom (`reference-slot.ts`) z naruszeniami i testy zestawu kontraktowego slotu | danaco-official | tak |
| `dist/`, `data/`, `node_modules/` | Zawartość zarządzana przez budowę i pnpm. | pnpm, `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
