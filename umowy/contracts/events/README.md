# umowy/contracts/events

## Cel
Rejestr typów zdarzeń i schematy JSON (2020-12) kopert zdarzeń fundamentu (`identity.*`, `billing.*`, `platform.*`, `home.*`; `architektura-nexus.md`, załączniki „Koperta zdarzeń i publikacja” oraz „Katalog zdarzeń fundamentu”) oraz aplikacji Free (`mail.*`, `one.*`, `cloud.*`, `photos.*`, `calendar.*`, `contacts.*`, `password.*`, `wallet.*`, `chat.*`, `search.*`; nazwy z plików właścicieli, dokument „Wspólne dane i synchronizacja”, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”). Plik `<typ>.v1.json` sprawdza całą kopertę: stałe `type` i `data_version`, wzorzec `source` wydawcy, `subject` oraz pola `data`; przykład z katalogu leży w polu `examples`.

## Kto korzysta
Wydawcy i odbiorcy zdarzeń (biblioteki `nexus-api-contracts` i `@nexus/api-contracts`), kontrola jakości repozytoriów, potok (`platform.*` do `zdarzenia.jsonl`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok kontraktów wspólnych platformy | tak |
| `envelope.schema.json` | wspólna koperta (8 pól) | krok kontraktów wspólnych platformy | tak |
| `forbidden-fields.json` | nazwy pól zakazanych w `data` i wyjątki per typ | krok kontraktów wspólnych platformy | tak |
| `registry.json` | rejestr: zamknięta lista grup konsumentów (`groups`) i wpisy 167 typów (właściciel, nadawcy `source`, wersja i plik schematu, obowiązkowość `data.object_id`, konsumenci, status, miejsce definicji) | krok rejestru typów zdarzeń | tak |
| `registry.schema.json` | schemat pliku `registry.json` (grupy konsumentów i wpisy typów, dokument „Wspólne dane i synchronizacja”, rozdział „Rejestr typów — schemat”) | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `declaration.schema.json` | schemat deklaracji `contracts/events.json` repozytorium składnika (publikowane typy ze `source`, grupy konsumentów z typami), kontrolowanej przez `nexus-contract check-events` | krok polecenia `nexus-contract check-events` | tak |
| `fixtures/` | pliki `valid/` i `invalid/` dla koperty i rejestru, sprawdzane przez `pytest` i `ajv` | krok schematów koperty i rejestru zdarzeń oraz plików wzorcowych | tak |
| `<typ>.v1.json` (58 plików fundamentu) | schemat koperty typu z przykładem | krok kontraktów wspólnych platformy | tak |
| `<typ>.v1.json` (109 plików aplikacji Free) | schemat koperty typu z przykładem; `data.object_id` tylko tam, gdzie wpis rejestru ma `object_id_required` | krok rejestru typów zdarzeń | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Niezgodna zmiana `data` oznacza nowy plik `<typ>.v<n>.json` obok poprzedniego.
