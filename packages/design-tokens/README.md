# @nexus/design-tokens

## Cel
Tokeny wizualne Nexusa w formacie W3C Design Tokens 2025 oraz generator ich wyjść: CSS (`--nx-*`), moduł JavaScript z typami, JSON z wartościami rozwiązanymi i nagłówek C++ dla Chromium. Źródłem wartości są tokeny Nexus AI (produkcja); od Nexus One przejęto mechanizmy: DTCG 2025, Style Dictionary, `data-theme`, test kontrastu i wyjście Chromium.

## Kto korzysta
Pakiety `@nexus/design-*`, interfejsy Nexusa, witryna, przeglądarka Nexus One (nagłówek Chromium), potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis pakietu | krok `design.02` | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy | kroki `design.01`, `design.02` | tak |
| `tokens/` | źródła tokenów DTCG: `base/`, `brand/`, `themes/` | krok `design.02` | tak |
| `src/` | `index.ts` (motywy), `contrast.ts`, `contrast-pairs.ts`, `generator/` (Style Dictionary i formaty wyjść) | kroki `design.01`, `design.02` | tak |
| `scripts/build.ts` | uruchomienie generatora (`pnpm --filter @nexus/design-tokens build`) | krok `design.02` | tak |
| `tests/` | testy: kontrast WCAG, równość ról w motywach, zgodność z Nexus AI, formaty wyjść; `fixtures/` zawiera kopię `nexus-ai/design-tokens/dist/tokens.css` | kroki `design.01`, `design.02` | tak |
| `dist/` | wynik budowy: `css/`, `js/`, `json/`, `chromium/` oraz skompilowany `index` | `pnpm build` | nie |

## Sprzątanie
`dist/` jest wynikiem budowy i nie trafia do gita. Reszta jest zarządzana przez git i kroki planu.

## Typy poza standardem DTCG
Wartości, których DTCG 2025 nie obejmuje, mają typ `string`: odstęp liter w `em`, promień ikony w `%`, styl obrysu, zakończenia linii ikon i `tabular-nums`. Skale i role są nazwane jak w Nexus AI, z przedrostkiem `--nx-`.
