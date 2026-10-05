# nexus-platform/contracts

## Cel
Kontrakty wspólne ekosystemu Nexus 2.0 w postaci danych: katalog typów błędów, schematy zdarzeń, trasy, lista „Free bez AI”, schemat kontekstu powłoki i wzorce nazw wycofanych. Źródło dla bibliotek `nexus-api-contracts` i `@nexus/api-contracts` oraz dla bramki.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `problemy.json` | katalog 19 typów błędów RFC 9457 (`architektura-nexus.md` zał. A.2) | krok `platforma.K01` | tak |
| `zdarzenia/` | koperta, pola zakazane i schematy `<typ>.v1.json` katalogu zdarzeń fundamentu (zał. A.5, A.6) | krok `platforma.K01` | tak |
| `trasy.json` | prefiksy `/api/<id>/` i porty 23 składników z HTTP w trzech środowiskach (zał. A.1.1, A.12, B) | krok `platforma.K01` | tak |
| `free-bez-ai.json` | jedna lista „Free bez AI”: pakiety zakazane, adresy i porty warstwy 3 (rozdz. 4) | krok `platforma.K01` | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 odpowiedzi `shell/context` | krok `platforma.K01` | tak |
| `wycofane-nazwy.txt` | wzorce nazw wycofanych (rozdz. 18), jedno wyrażenie na wiersz | krok `platforma.E27` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
