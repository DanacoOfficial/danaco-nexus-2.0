# nexus-design/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `shell-contract.test.ts` | test kontraktowy: schemat `ShellContext` v1 (przykład z 2.4.2, pliki wzorcowe), `extensions/premium.json`, katalog problemów | krok `design.10` | tak |
| `shell-guards.test.ts` | kontrole granic powłoki: brak tokenów, trasy z prefiksem aplikacji, brak zależności od agenta, teksty tylko w słowniku, rozmiar plików i funkcji | krok `design.10` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
