# nexus-design/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `shell-contract.test.ts` | test kontraktowy: schemat `ShellContext` v1 (przykład z rozdziału „Powłoka nawigacji — kontrakt”, pliki wzorcowe), `extensions/premium.json`, katalog problemów | danaco-official | tak |
| `shell-guards.test.ts` | kontrole granic powłoki: brak tokenów, trasy z prefiksem aplikacji, brak zależności od agenta, teksty tylko w słowniku, rozmiar plików i funkcji | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.
