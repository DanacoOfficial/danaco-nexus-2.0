# nexus-platform/contracts/zdarzenia

## Cel
Schematy JSON (2020-12) kopert zdarzeń fundamentu: `identity.*`, `billing.*`, `platform.*`, `home.*` (`architektura-nexus.md` zał. A.5 i A.6). Plik `<typ>.v1.json` sprawdza całą kopertę: stałe `type` i `data_version`, wzorzec `source` wydawcy, `subject` oraz pola `data`; przykład z katalogu leży w polu `examples`.

## Kto korzysta
Wydawcy i odbiorcy zdarzeń (biblioteki `nexus-api-contracts` i `@nexus/api-contracts`), bramka repozytoriów, potok (`platform.*` do `zdarzenia.jsonl`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.K01` | tak |
| `envelope.schema.json` | wspólna koperta (8 pól) | krok `platforma.K01` | tak |
| `forbidden-fields.json` | nazwy pól zakazanych w `data` i wyjątki per typ | krok `platforma.K01` | tak |
| `registry.schema.json` | schemat pliku `registry.json` (grupy konsumentów i wpisy typów, `solutions/04-r04.md` rozdz. 5.9) | krok `r04.R01` | tak |
| `fixtures/` | pliki `valid/` i `invalid/` dla koperty i rejestru, sprawdzane przez `pytest` i `ajv` | krok `r04.R01` | tak |
| `<typ>.v1.json` (58 plików) | schemat koperty typu z przykładem | krok `platforma.K01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Niezgodna zmiana `data` oznacza nowy plik `<typ>.v<n>.json` obok poprzedniego.
