# nexus-one/tools

## Cel
Skrypty deweloperskie, budowy i pakowania, bez logiki produkcyjnej.

## Kto korzysta
Autorzy składnika, potok budowy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `scripts/` | skan bezpieczeństwa i kontrole dokumentacji | krok `one.01` | tak |
| `packaging/` | miejsce pakowania wydań Linux, Windows i Android (kroki `one.11`, `one.12`, `one.26`) | krok `one.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
