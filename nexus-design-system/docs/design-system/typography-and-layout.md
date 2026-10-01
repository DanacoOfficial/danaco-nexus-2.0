# Typografia i układ

## Krój

Inter (zmienny, OFL) dla interfejsu; JetBrains Mono dla kodu (odpowiedzi asystenta). Zapasowe: Segoe UI Variable
(Windows), `-apple-system` (macOS), `system-ui`.

## Skala

| Token                | Rozmiar | Użycie                                              |
| -------------------- | ------- | --------------------------------------------------- |
| `font.size.caption`  | 12 px   | skróty klawiszowe, znaczniki                        |
| `font.size.body-sm`  | 13 px   | tekst pomocniczy, małe przyciski                    |
| `font.size.body`     | 14 px   | tekst interfejsu (domyślny — jak Fluent i Chromium) |
| `font.size.body-lg`  | 16 px   | tytuł panelu, duże przyciski                        |
| `font.size.title-sm` | 18 px   | tytuł karty                                         |
| `font.size.title`    | 22 px   | tytuł dialogu, sekcji ustawień                      |
| `font.size.headline` | 28 px   | nagłówek strony wewnętrznej                         |
| `font.size.display`  | 40 px   | powitanie na New Tab                                |

Reguły: maks. 3 rozmiary na widok; waga 600 tylko dla tytułów i przycisków; interlinia `normal` (1,45) dla tekstu,
`tight` (1,2) dla tytułów; długość wiersza tekstu ciągłego ≤ 72 znaki.

## Odstępy

Siatka 4 px: `space.1` = 2 px … `space.11` = 64 px. Wewnątrz kontrolki: `space.3`–`space.5`; między kontrolkami w grupie:
`space.3`–`space.4`; między grupami: `space.7`+; marginesy strony: `space.8` (≥ 1024 px szerokości) lub `space.5`.

## Promienie

| Token             | Użycie                                 |
| ----------------- | -------------------------------------- |
| `radius.sm` 4 px  | checkbox, znaczniki w tekście          |
| `radius.md` 8 px  | przyciski, pola, pozycje menu          |
| `radius.lg` 12 px | karty, menu, toasty                    |
| `radius.xl` 16 px | dialogi                                |
| `radius.pill`     | przełączniki, znaczniki, paski postępu |

Reguła zagnieżdżenia: promień wewnętrzny = promień zewnętrzny − odstęp (np. pozycja menu 8 px w menu 12 px z odstępem 4 px).

## Warstwy (z-index)

`base` 0 < `raised` 10 < `sticky` 100 < `sidebar` 200 < `dropdown` 300 < `overlay` 400 < `modal` 500 < `toast` 600 < `tooltip` 700.
Dialogi i menu korzystają z top layer (`<dialog>`, `popover`) — z-index ich nie dotyczy; tokeny porządkują resztę.
