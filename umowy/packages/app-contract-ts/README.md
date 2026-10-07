# @nexus/app-contract (TypeScript)

## Cel
Strażnik wyjścia HTTP (warstwa 5 kontraktu aplikacji Free, `solutions/04-r04.md` rozdz. 15.2) dla `undici` i globalnego `fetch`: żądanie serwera aplikacji Free do hosta lub trasy usługi Premium z `premium-targets.json` jest zliczane w `nexus_app_contract_egress_violations_total` i, zależnie od `NEXUS_PREMIUM_EGRESS_GUARD` (`off`, `warn`, `fail`), zapisywane jako ostrzeżenie albo kończy się wyjątkiem `PremiumEgressViolation`.

Podścieżka `@nexus/app-contract/testing` (krok `r04.K02`) zawiera testy kontraktowe slotu punktów rozszerzeń (`ExtensionSlot`, `nx-extension-slot`): zestaw `defineSlotContract` uruchamia opisane w `platforma/docs/extension-slot-spec.md` zachowania na dowolnej implementacji podłączonej przez adapter `SlotHarness`.

## Kto korzysta
Serwery aplikacji Free i `nexus-home` (wywołanie `activateEgressGuard` przy starcie), potok wydań `nexus-releases`; adaptery slotu React i Lit w `nexus-design` (plan design).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i budowa | krok `r04.K05` | tak |
| `src/premium/` | tryb, dopasowanie celów, strażnik i licznik, wpięcie w `undici` i `fetch`, aktywacja | krok `r04.K05` | tak |
| `src/contracts-data.ts` | odczyt schematów z `contracts/` albo z `data/` zbudowanego pakietu | krok `r04.K05` | tak |
| `src/testing/` | specyfikacja wykonywalna (`slot-spec.ts`), adapter `SlotHarness`, rejestrator sieci, scenariusze z plików wzorcowych, sprawdzenia trybów hidden, teaser i aktywnego, powiązanie z vitest | krok `r04.K02` | tak |
| `scripts/copy-contracts.mjs` | kopiuje schemat listy celów do `data/` przy budowie | krok `r04.K05` | tak |
| `test/` | testy jednostkowe, testy na lokalnym serwerze odbiorczym, implementacja odniesienia slotu w jsdom (`reference-slot.ts`) z naruszeniami i testy zestawu kontraktowego slotu | kroki `r04.K05`, `r04.K02` | tak |
| `dist/`, `data/`, `node_modules/` | Zawartość zarządzana przez budowę i pnpm. | pnpm, `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
