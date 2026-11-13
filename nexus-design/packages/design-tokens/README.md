# @nexus/design-tokens

## Cel
Tokeny wizualne Nexusa w formacie W3C Design Tokens 2025 oraz generator ich wyjść: CSS (`--nx-*`), moduł JavaScript z typami, JSON z wartościami rozwiązanymi i nagłówek C++ dla Chromium. Źródłem wartości są tokeny Nexus AI (produkcja); od Nexus One przejęto mechanizmy: DTCG 2025, Style Dictionary, `data-theme`, test kontrastu i wyjście Chromium.

## Kto korzysta
Pakiety `@nexus/design-*`, interfejsy Nexusa, witryna, przeglądarka Nexus One (nagłówek Chromium), potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis pakietu | krok „@nexus/design-tokens” | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | konfiguracja pakietu i budowy | kroki „Repozytorium nexus-design/kod z szablonu” i „@nexus/design-tokens” | tak |
| `compat/` | mapy warstw zgodności: `nexus-ai.json`, `nexus-mail.json` (stara zmienna CSS → zmienna `--nx-*`); źródło arkuszy `dist/css/compat/*.css` i narzędzi `tools/codemods` | krok „Warstwy zgodności” | tak, do wersji 2.0.0 |
| `tokens/` | źródła tokenów DTCG: `base/`, `brand/`, `themes/` | krok „@nexus/design-tokens” | tak |
| `src/` | `index.ts` (motywy), `contrast.ts`, `contrast-pairs.ts`, `generator/` (Style Dictionary, formaty wyjść i warstwy zgodności `compat.ts`) | kroki „Repozytorium nexus-design/kod z szablonu” i „@nexus/design-tokens” | tak |
| `scripts/build.ts` | uruchomienie generatora (`pnpm --filter @nexus/design-tokens build`) | krok „@nexus/design-tokens” | tak |
| `tests/` | testy: kontrast WCAG, równość ról w motywach, zgodność z Nexus AI, formaty wyjść; `fixtures/` zawiera kopię `nexus-ai/design-tokens/dist/tokens.css` z Nexusa 1.0 (repozytorium `danaco-nexus`) i skróconą kopię `nexus-mail/packages/design-system/dist/css/tokens.css` (motyw jasny w całości, pozostałe motywy tylko role) | kroki „Repozytorium nexus-design/kod z szablonu”, „@nexus/design-tokens” i „Warstwy zgodności” | tak |
| `dist/` | wynik budowy: `css/` (w tym `css/compat/`), `js/`, `json/`, `chromium/` oraz skompilowany `index` | `pnpm build` | nie |

## Sprzątanie
`dist/` jest wynikiem budowy i nie trafia do gita. Reszta jest zarządzana przez git i kroki planu.

## Typy poza standardem DTCG
Wartości, których DTCG 2025 nie obejmuje, mają typ `string`: odstęp liter w `em`, promień ikony w `%`, styl obrysu, zakończenia linii ikon i `tabular-nums`. Skale i role są nazwane jak w Nexus AI, z przedrostkiem `--nx-`.

## Warstwy zgodności
`dist/css/compat/nexus-ai.css` i `dist/css/compat/nexus-mail.css` ładuje się po `css/tokens.css`. Każdy alias to `--stara-nazwa: var(--nx-…)` w zakresach `:root`, `[data-theme]` i selektorach starej aplikacji, więc zmienna pochodna liczy się z wartości motywu tego samego elementu. Dla Nexus AI arkusz utrzymuje też selektor `.dark` (role motywu ciemnego); dla Nexus Mail wygaszony motyw `midnight` dostaje role motywu ciemnego. Mapa `compat/nexus-mail.json` wiąże skale Nexus Mail z najbliższymi stopniami skal Nexus AI według ΔE (CIE76); tolerancje odchyleń sprawdza `tests/compat-values.test.ts`. Warstwy znikają w wersji 2.0.0.
