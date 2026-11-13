# umowy/contracts/events/fixtures

## Cel
Pliki wzorcowe dla schematów `envelope.schema.json`, `forbidden-fields.json` i `registry.schema.json`. Każdy plik z `valid/` musi zostać przyjęty, każdy plik z `invalid/` odrzucony; sprawdzają to testy `pytest` (`jsonschema`) i `vitest` (`ajv`) na tych samych plikach.

## Kto korzysta
Testy kontraktowe (`umowy/tests/test_event_fixtures.py`, `packages/api-contracts-ts/test`), kontrola jakości repozytoriów, autorzy bibliotek szyny zdarzeń.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `valid/koperta-*.json` | koperty przyjęte: schemat koperty i brak pól zakazanych w `data` (w tym przykłady z `architektura-nexus.md`, załącznik „Koperta zdarzeń i publikacja”, oraz z dokumentu „Wspólne dane i synchronizacja”, rozdział „Koperta (wiążąca)”) | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `valid/rejestr-*.json` | rejestry typów przyjęte przez `registry.schema.json` | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `invalid/koperta-*.json` | koperty odrzucone; nazwa pliku opisuje wadę (stara koperta z `event_id`, `source` bez procesu, `object_id` poza `data`, pole zakazane w `data` itd.) | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `invalid/rejestr-*.json` | rejestry odrzucone przez `registry.schema.json`; nazwa pliku opisuje wadę | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Nowa reguła schematu dostaje co najmniej jeden plik w `valid/` i jeden w `invalid/`; prefiks nazwy (`koperta-` albo `rejestr-`) wybiera schemat, którym plik jest sprawdzany.
