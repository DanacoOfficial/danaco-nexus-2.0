# umowy/packages

## Cel
Pakiety kontraktowe Nexus 2.0 (Python i TypeScript): kontrakty API, kontrakt aplikacji, szyna zdarzeń.

## Kto korzysta
Platforma, aplikacje Nexus 2.0 (indeks pakietów `nexus`, rejestr npm), agenci budowy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `api-contracts-python/` | pakiet `nexus-api-contracts` | krok kontraktów wspólnych platformy | tak |
| `api-contracts-ts/` | pakiet `@nexus/api-contracts` | krok kontraktów wspólnych platformy | tak |
| `app-contract-python/` | pakiet `nexus-app-contract` i polecenie `nexus-contract` (kontrakt aplikacji Free) | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `events-python/` | pakiet `nexus-events` i polecenie `nexus-events` (szyna zdarzeń) | krok biblioteki szyny zdarzeń w Pythonie | tak |
| `events-ts/` | pakiet `@nexus/events` (szyna zdarzeń, odpowiednik `events-python`) | krok biblioteki szyny zdarzeń w TypeScripcie | tak |
| `app-contract-ts/` | pakiet `@nexus/app-contract` (strażnik wyjścia HTTP po stronie serwera) | krok strażnika wyjścia HTTP aplikacji Free | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
