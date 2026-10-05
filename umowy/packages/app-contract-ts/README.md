# @nexus/app-contract (TypeScript)

## Cel
Strażnik wyjścia HTTP (warstwa 5 kontraktu aplikacji Free, `solutions/04-r04.md` rozdz. 15.2) dla `undici` i globalnego `fetch`: żądanie serwera aplikacji Free do hosta lub trasy usługi Premium z `premium-targets.json` jest zliczane w `nexus_app_contract_egress_violations_total` i, zależnie od `NEXUS_PREMIUM_EGRESS_GUARD` (`off`, `warn`, `fail`), zapisywane jako ostrzeżenie albo kończy się wyjątkiem `PremiumEgressViolation`.

## Kto korzysta
Serwery aplikacji Free i `nexus-home` (wywołanie `activateEgressGuard` przy starcie), potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i budowa | krok `r04.K05` | tak |
| `src/premium/` | tryb, dopasowanie celów, strażnik i licznik, wpięcie w `undici` i `fetch`, aktywacja | krok `r04.K05` | tak |
| `src/contracts-data.ts` | odczyt schematów z `contracts/` albo z `data/` zbudowanego pakietu | krok `r04.K05` | tak |
| `scripts/copy-contracts.mjs` | kopiuje schemat listy celów do `data/` przy budowie | krok `r04.K05` | tak |
| `test/` | testy jednostkowe i testy na lokalnym serwerze odbiorczym | krok `r04.K05` | tak |
| `dist/`, `data/`, `node_modules/` | Zawartość zarządzana przez budowę i pnpm. | pnpm, `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
