# @nexus/entitlements

## Cel
Biblioteka TypeScript uprawnień planów Nexusa. Zawiera typy problemów `PremiumRequiredProblem` (402 `wymagany-premium`) i `PlanLimitProblem` (429 `limit-planu`) oraz funkcję `bannerPropsFromProblem`, jedyne miejsce mapowania problemu na dane banera (`architektura-platnosci.md` część U rozdz. 2.8.3). Komponenty wizualne banerów należą do `nexus-design`; pakiet nie zależy od `@nexus/agent*` ani od przeglądarki.

## Kto korzysta
Powłoka `@nexus/design-shell`, aplikacje Nexusa i usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/problems.ts` | typy i strażniki problemów 402 i 429 | krok `platnosci.U11` | tak |
| `src/banner.ts` | `bannerPropsFromProblem` | krok `platnosci.U11` | tak |
| `src/messages.ts` | słownik tekstów banerów, nazw usług i planów | krok `platnosci.U11` | tak |
| `src/usage.ts` | formatowanie zużycia limitu | krok `platnosci.U11` | tak |
| `src/index.ts` | publiczny interfejs pakietu | krok `platnosci.U11` | tak |
| `tests/` | testy migawek, strażników i zależności | krok `platnosci.U11` | tak |
| `dist/` | wynik budowy | `pnpm build` | nie |

## Sprzątanie
Zawartość `dist/` jest ignorowana przez git i odtwarzana budową.
