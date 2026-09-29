# Kolor i motywy

## Warstwy tokenów

1. **Prymitywy** (`src/core/color.json`): skale `iris` (akcent marki), `cyan` (akcent pomocniczy logo), `neutral`.
2. **Semantyczne** (`src/themes/<motyw>.json`): `bg.*`, `fg.*`, `accent.*`, `border.*`, `status.*`, `shadow.*`.
3. **Komponentowe**: brak osobnej warstwy — komponenty używają tokenów semantycznych bezpośrednio (mniej pośrednich nazw do utrzymania).

Komponenty nigdy nie odwołują się do prymitywów.

## Role

| Token                                  | Użycie                                             | Wymóg kontrastu                               |
| -------------------------------------- | -------------------------------------------------- | --------------------------------------------- |
| `bg.canvas`                            | tło okna, strony                                   | —                                             |
| `bg.surface`                           | karty, panele, pola                                | —                                             |
| `bg.surface-raised`                    | menu, popovery, toasty                             | —                                             |
| `bg.subtle`                            | hover, zaznaczenie wiersza, tor przełącznika       | —                                             |
| `bg.overlay`                           | dialog                                             | —                                             |
| `fg.default` / `fg.muted` / `fg.faint` | tekst główny / drugorzędny / pomocniczy            | 4,5:1 na każdym `bg.*`                        |
| `fg.accent`                            | linki, przycisk `ghost`, aktywna karta             | 4,5:1 na każdym `bg.*`                        |
| `accent.default/hover/active`          | przycisk `primary`, przełącznik włączony           | `fg.on-accent` 4,5:1; sam akcent 3:1 na tłach |
| `accent.subtle` + `accent.on-subtle`   | wybrany element listy, znacznik                    | 4,5:1                                         |
| `border.default`                       | separatory dekoracyjne                             | brak (nie niesie informacji)                  |
| `border.strong`                        | obrys pól i kontrolek                              | 3:1                                           |
| `border.focus`                         | pierścień fokusu                                   | 3:1                                           |
| `status.<ton>.fg/bg`                   | komunikaty sukcesu, ostrzeżenia, błędu, informacji | 4,5:1                                         |

## Motywy

| Motyw    | Charakter                                                                          | Kiedy                                                  |
| -------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Light    | jasny, lekko chłodny `#f7f7fb`                                                     | domyślny                                               |
| Dark     | grafit `#121118`, akcent rozjaśniony do `#9a8fff`                                  | preferencja systemu lub wybór                          |
| AMOLED   | czysta czerń `#000000`, bez cieni (na czerni niewidoczne) — separacja obramowaniem | ekrany OLED, oszczędzanie energii                      |
| Midnight | granat `#0b1020`, chłodniejszy akcent `#8f9dff`                                    | praca wieczorem; mniej kontrastu luminancji niż AMOLED |

Wybór motywu: atrybut `data-theme` na `<html>` (WebUI i portale), w ramie C++ — `nexus::tokens::k<Motyw>Theme`
w mikserze kolorów.

## Dodanie koloru

1. Token semantyczny we **wszystkich czterech** plikach motywów (generator C++ odrzuca niepełny zestaw).
2. Jeśli token jest tłem lub tekstem — nowe pary w `src/contrast-pairs.ts`.
3. `pnpm --filter @nexus/tokens test` — test kontrastu musi przejść w każdym motywie.
