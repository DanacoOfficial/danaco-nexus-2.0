# umowy/contracts/events

## Cel
Rejestr typów zdarzeń i schematy JSON (2020-12) kopert zdarzeń fundamentu (`identity.*`, `billing.*`, `platform.*`, `home.*`; `architektura-nexus.md` zał. A.5 i A.6) oraz aplikacji Free (`mail.*`, `one.*`, `cloud.*`, `photos.*`, `calendar.*`, `contacts.*`, `password.*`, `wallet.*`, `chat.*`, `search.*`; nazwy z plików właścicieli, `solutions/04-r04.md` rozdz. 5.10). Plik `<typ>.v1.json` sprawdza całą kopertę: stałe `type` i `data_version`, wzorzec `source` wydawcy, `subject` oraz pola `data`; przykład z katalogu leży w polu `examples`.

## Kto korzysta
Wydawcy i odbiorcy zdarzeń (biblioteki `nexus-api-contracts` i `@nexus/api-contracts`), kontrola jakości repozytoriów, potok (`platform.*` do `zdarzenia.jsonl`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.K01` | tak |
| `envelope.schema.json` | wspólna koperta (8 pól) | krok `platforma.K01` | tak |
| `forbidden-fields.json` | nazwy pól zakazanych w `data` i wyjątki per typ | krok `platforma.K01` | tak |
| `registry.json` | rejestr: zamknięta lista grup konsumentów (`groups`) i wpisy 167 typów (właściciel, nadawcy `source`, wersja i plik schematu, obowiązkowość `data.object_id`, konsumenci, status, miejsce definicji) | krok `r04.R02` | tak |
| `registry.schema.json` | schemat pliku `registry.json` (grupy konsumentów i wpisy typów, `solutions/04-r04.md` rozdz. 5.9) | krok `r04.R01` | tak |
| `declaration.schema.json` | schemat deklaracji `contracts/events.json` repozytorium składnika (publikowane typy ze `source`, grupy konsumentów z typami), kontrolowanej przez `nexus-contract check-events` | krok `r04.R06` | tak |
| `fixtures/` | pliki `valid/` i `invalid/` dla koperty i rejestru, sprawdzane przez `pytest` i `ajv` | krok `r04.R01` | tak |
| `<typ>.v1.json` (58 plików fundamentu) | schemat koperty typu z przykładem | krok `platforma.K01` | tak |
| `<typ>.v1.json` (109 plików aplikacji Free) | schemat koperty typu z przykładem; `data.object_id` tylko tam, gdzie wpis rejestru ma `object_id_required` | krok `r04.R02` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Niezgodna zmiana `data` oznacza nowy plik `<typ>.v<n>.json` obok poprzedniego.
