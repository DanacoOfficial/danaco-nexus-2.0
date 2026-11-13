# nexus-home/plany-i-platnosci/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `api/` | pakiet `nexus_billing`: trzy aplikacje FastAPI (publiczna, wewnętrzna, webhooki), konfiguracja, baza, uwierzytelnianie, idempotencja, kontrole gotowości | krok „Szkielet nexus-billing” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
