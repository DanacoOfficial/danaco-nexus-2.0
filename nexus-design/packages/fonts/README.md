# @nexus/design-fonts

## Cel
Kroje interfejsów Nexusa: Inter Variable (interfejs i tekst), Figtree (nagłówki), Cascadia Code (kod). Pliki to zmienne podzbiory woff2 z łacińskimi znakami i polskimi znakami diakrytycznymi, na licencji SIL OFL 1.1.

## Kto korzysta
Wszystkie interfejsy Nexusa i witryna: `import "@nexus/design-fonts/fonts.css"`; pliki dostępne także pod `@nexus/design-fonts/woff2/*`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `fonts.css` | deklaracje `@font-face` (`font-display: swap`, `unicode-range`) | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `woff2/inter.woff2` | Inter Variable 4.001, oś `wght` 400–600 | krok „@nexus/design-fonts, @nexus/design-icons” (przeniesiony z Nexus AI) | tak |
| `woff2/figtree.woff2` | Figtree 2.002, oś `wght` 500–800 | krok „@nexus/design-fonts, @nexus/design-icons” (przeniesiony z Nexus AI) | tak |
| `woff2/cascadia.woff2` | Cascadia Code 2407.024, oś `wght` 200–700 | krok „@nexus/design-fonts, @nexus/design-icons” (przeniesiony z Nexus AI) | tak |
| `OFL.txt` | noty autorskie i licencja SIL OFL 1.1 | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `tests/` | testy pakietu | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `package.json` | manifest pakietu | krok „@nexus/design-fonts, @nexus/design-icons” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Nowy krój albo podzbiór dopisuje się do `fonts.css` i do wykazu.
