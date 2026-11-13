# umowy/contracts/extensions/fixtures

## Cel
Pliki wzorcowe dla schematu `premium-extensions.schema.json`. Każdy plik z `valid/` musi zostać przyjęty, każdy plik z `invalid/` odrzucony z komunikatem wskazującym załącznik „Punkty rozszerzeń Premium” z `architektura-nexus.md` (w treści komunikatu zapisany jako „zał. A.8”); sprawdzają to testy pakietu `nexus-app-contract` (`packages/app-contract-python/tests/test_extensions.py`). Karta panelu startowego jest sprawdzana przykładem `examples/premium-extensions.home.json` (`tests/test_example_declarations.py`).

## Kto korzysta
Testy pakietu `nexus-app-contract`, kontrola jakości repozytoriów, autorzy deklaracji `extensions/premium.json`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `valid/*.json` | deklaracje przyjęte: punkt `teaser`, pięć punktów Nexus Mail, powierzchnia `browser`, dane typu `enum`, dane puste, miejsce bez `route` i `trigger`, status `active`, dostawca `memory` | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `invalid/*.json` | deklaracje odrzucone; nazwa pliku opisuje wadę (pole spoza schematu w korzeniu, punkcie, miejscu, danej i lejku, brak pola, identyfikator obcej aplikacji, zakresy bez `nexus.agent`, wartość spoza listy, lejek obcej aplikacji, dana typu `string` itd.) | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Nowa reguła schematu dostaje co najmniej jeden plik w `valid/` albo `invalid/` i wpis oczekiwanego komunikatu w teście.
