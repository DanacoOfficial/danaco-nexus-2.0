# nexus-home/strona/apps/web/src/scripts

## Cel
Skrypty przeglądarkowe.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `site.js` | menu na telefonie, przełącznik motywu, wyciszenie animacji | krok „Potok kontroli jakości witryny” | tak |
| `search.js` | wyszukiwarka /pomoc/szukaj po stronie przeglądarki | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `contact.js` | walidacja i wysyłka formularza `/kontakt` do `POST /api/platform/v1/support/kontakt` | krok „Strona kontaktu i dokumenty prawne” | tak |
| `film.js` | plakaty filmów po załadowaniu strony i napisy przy pierwszym odtworzeniu | krok „Strony usług Premium” | tak |
| `hero-variants.js` | zmiana haseł na pierwszym ekranie /premium w pętli (bez zmiany przy wyciszonych animacjach) | krok „Strony usług Premium” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
