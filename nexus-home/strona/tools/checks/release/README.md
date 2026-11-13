# nexus-home/strona/tools/checks/release

## Cel
Elementy kontroli wersji (rozdział „Kontrola wersji”).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `serve.mjs` | serwer statyczny wariantu | krok „Potok kontroli jakości witryny” | tak |
| `weight.mjs` | waga HTML, CSS i JS | krok „Potok kontroli jakości witryny” | tak |
| `browser.mjs` | axe, przewijanie w poziomie, klawiatura, cele dotyku | krok „Potok kontroli jakości witryny” | tak |
| `lighthouse.mjs` | pomiar i progi Lighthouse | krok „Potok kontroli jakości witryny” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
