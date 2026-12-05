<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/schemas/events/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# contracts/schemas/events

## Cel
Rejestr typów zdarzeń i schematy JSON (2020-12) kopert zdarzeń fundamentu (`identity.*`, `billing.*`, `platform.*`, `home.*`; `architektura-nexus.md`, załączniki „Koperta zdarzeń i publikacja” oraz „Katalog zdarzeń fundamentu”) oraz aplikacji Free (`mail.*`, `one.*`, `cloud.*`, `photos.*`, `calendar.*`, `contacts.*`, `password.*`, `wallet.*`, `chat.*`, `search.*`; nazwy z plików właścicieli, dokument „Wspólne dane i synchronizacja”, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”). Plik `<typ>.v1.json` sprawdza całą kopertę: stałe `type` i `data_version`, wzorzec `source` wydawcy, `subject` oraz pola `data`; przykład z katalogu leży w polu `examples`.

## Kto korzysta
Wydawcy i odbiorcy zdarzeń (biblioteki `nexus-api-contracts` i `@nexus/api-contracts`), kontrola jakości repozytoriów, potok (`platform.*` do `zdarzenia.jsonl`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `envelope.schema.json` | wspólna koperta (8 pól) | danaco-official | tak |
| `forbidden-fields.json` | nazwy pól zakazanych w `data` i wyjątki per typ | danaco-official | tak |
| `registry.json` | rejestr: zamknięta lista grup konsumentów (`groups`) i wpisy 167 typów (właściciel, nadawcy `source`, wersja i plik schematu, obowiązkowość `data.object_id`, konsumenci, status, miejsce definicji) | danaco-official | tak |
| `registry.schema.json` | schemat pliku `registry.json` (grupy konsumentów i wpisy typów, dokument „Wspólne dane i synchronizacja”, rozdział „Rejestr typów — schemat”) | danaco-official | tak |
| `declaration.schema.json` | schemat deklaracji `contracts/events.json` repozytorium składnika (publikowane typy ze `source`, grupy konsumentów z typami), kontrolowanej przez `nexus-contract check-events` | danaco-official | tak |
| `fixtures/` | pliki `valid/` i `invalid/` dla koperty i rejestru, sprawdzane przez `pytest` i `ajv` | danaco-official | tak |
| `<typ>.v1.json` (58 plików fundamentu) | schemat koperty typu z przykładem | danaco-official | tak |
| `<typ>.v1.json` (109 plików aplikacji Free) | schemat koperty typu z przykładem; `data.object_id` tylko tam, gdzie wpis rejestru ma `object_id_required` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Niezgodna zmiana `data` oznacza nowy plik `<typ>.v<n>.json` obok poprzedniego.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
