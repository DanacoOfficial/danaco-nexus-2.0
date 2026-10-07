# umowy/packages

## Cel
Pakiety kontraktowe Nexus 2.0 (Python i TypeScript): kontrakty API, kontrakt aplikacji, szyna zdarzeń.

## Kto korzysta
Platforma, aplikacje Nexus 2.0 (indeks pakietów `nexus`, rejestr npm), agenci budowy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `api-contracts-python/` | pakiet `nexus-api-contracts` | krok `platforma.K01` | tak |
| `api-contracts-ts/` | pakiet `@nexus/api-contracts` | krok `platforma.K01` | tak |
| `app-contract-python/` | pakiet `nexus-app-contract` i polecenie `nexus-contract` (kontrakt aplikacji Free) | krok `r04.K01` | tak |
| `events-python/` | pakiet `nexus-events` i polecenie `nexus-events` (szyna zdarzeń) | krok `r04.R04` | tak |
| `events-ts/` | pakiet `@nexus/events` (szyna zdarzeń, odpowiednik `events-python`) | krok `r04.R05` | tak |
| `app-contract-ts/` | pakiet `@nexus/app-contract` (strażnik wyjścia HTTP warstwy 5) | krok `r04.K05` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
