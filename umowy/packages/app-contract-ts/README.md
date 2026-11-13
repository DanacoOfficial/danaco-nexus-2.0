# @nexus/app-contract (TypeScript)

## Cel
Strażnik wyjścia HTTP (serwerowa warstwa ochrony „Free bez AI” kontraktu aplikacji Free, dokument „Wspólne dane i synchronizacja”, rozdział „Pięć warstw ochrony „Free bez AI””) dla `undici` i globalnego `fetch`: żądanie serwera aplikacji Free do hosta lub trasy usługi Premium z `premium-targets.json` jest zliczane w `nexus_app_contract_egress_violations_total` i, zależnie od `NEXUS_PREMIUM_EGRESS_GUARD` (`off`, `warn`, `fail`), zapisywane jako ostrzeżenie albo kończy się wyjątkiem `PremiumEgressViolation`.

Podścieżka `@nexus/app-contract/testing` (krok testów kontraktowych slotu rozszerzeń) zawiera testy kontraktowe slotu punktów rozszerzeń (`ExtensionSlot`, `nx-extension-slot`): zestaw `defineSlotContract` uruchamia opisane w `platforma/docs/extension-slot-spec.md` zachowania na dowolnej implementacji podłączonej przez adapter `SlotHarness`.

## Kto korzysta
Serwery aplikacji Free i `nexus-home` (wywołanie `activateEgressGuard` przy starcie), potok wydań `nexus-releases`; adaptery slotu React i Lit w `nexus-design` (plan design).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i budowa | krok strażnika wyjścia HTTP aplikacji Free | tak |
| `src/premium/` | tryb, dopasowanie celów, strażnik i licznik, wpięcie w `undici` i `fetch`, aktywacja | krok strażnika wyjścia HTTP aplikacji Free | tak |
| `src/contracts-data.ts` | odczyt schematów z `contracts/` albo z `data/` zbudowanego pakietu | krok strażnika wyjścia HTTP aplikacji Free | tak |
| `src/testing/` | specyfikacja wykonywalna (`slot-spec.ts`), adapter `SlotHarness`, rejestrator sieci, scenariusze z plików wzorcowych, sprawdzenia trybów hidden, teaser i aktywnego, powiązanie z vitest | krok testów kontraktowych slotu rozszerzeń | tak |
| `scripts/copy-contracts.mjs` | kopiuje schemat listy celów do `data/` przy budowie | krok strażnika wyjścia HTTP aplikacji Free | tak |
| `test/` | testy jednostkowe, testy na lokalnym serwerze odbiorczym, implementacja odniesienia slotu w jsdom (`reference-slot.ts`) z naruszeniami i testy zestawu kontraktowego slotu | kroki strażnika wyjścia HTTP aplikacji Free oraz testów kontraktowych slotu rozszerzeń | tak |
| `dist/`, `data/`, `node_modules/` | Zawartość zarządzana przez budowę i pnpm. | pnpm, `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
