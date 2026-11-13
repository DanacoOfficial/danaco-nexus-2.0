# @nexus/entitlements

## Cel
Biblioteka TypeScript uprawnień planów Nexusa. Zawiera typy problemów `PremiumRequiredProblem` (402 `wymagany-premium`) i `PlanLimitProblem` (429 `limit-planu`) oraz funkcję `bannerPropsFromProblem`, jedyne miejsce mapowania problemu na dane banera (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla `architektura-design.md`”). Komponenty wizualne banerów należą do `nexus-design`; pakiet nie zależy od `@nexus/agent*` ani od przeglądarki.

## Kto korzysta
Powłoka `@nexus/design-shell`, aplikacje Nexusa i usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/problems.ts` | typy i strażniki problemów 402 i 429 | krok „Kontrakt banerów” | tak |
| `src/banner.ts` | `bannerPropsFromProblem` | krok „Kontrakt banerów” | tak |
| `src/messages.ts` | słownik tekstów banerów, nazw usług i planów | krok „Kontrakt banerów” | tak |
| `src/usage.ts` | formatowanie zużycia limitu | krok „Kontrakt banerów” | tak |
| `src/index.ts` | publiczny interfejs pakietu | krok „Kontrakt banerów” | tak |
| `tests/` | testy migawek, strażników i zależności | krok „Kontrakt banerów” | tak |
| `dist/` | wynik budowy | `pnpm build` | nie |

## Sprzątanie
Zawartość `dist/` jest ignorowana przez git i odtwarzana budową.
