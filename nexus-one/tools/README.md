# nexus-one/tools

## Cel
Skrypty deweloperskie, budowy i pakowania, bez logiki produkcyjnej.

## Kto korzysta
Autorzy składnika, potok budowy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `scripts/` | skan bezpieczeństwa i kontrole dokumentacji | krok „Przebudowa repozytorium nexus-one” | tak |
| `packaging/` | miejsce pakowania wydań Linux, Windows i Android (kroki „Pakowanie Linux i repozytorium apt/rpm”, „Windows: budowa, instalator, aktualizacje” i „Android”) | krok „Przebudowa repozytorium nexus-one” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
