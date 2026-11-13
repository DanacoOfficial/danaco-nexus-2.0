# nexus-home/konta/tools

## Cel
Skrypty deweloperskie, budowy i pakowania, bez logiki produkcyjnej.

## Kto korzysta
Autorzy składnika, potok budowy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `build_artifact.py` | budowa koła `nexus-identity-api` do `dist/wheels/` | krok „Szkielet repozytorium nexus-identity” | tak |
| `test_build_artifact.py` | test budowy artefaktu | krok „Szkielet repozytorium nexus-identity” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
