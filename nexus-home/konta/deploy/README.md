# nexus-home/konta/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez platformę (`repozytorium/platforma`).

## Kto korzysta
Platforma (`repozytorium/platforma`) i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `systemd/` | jednostki serwera i procesu roboczego dla produkcji, testu i przedsionka (`danaco-nexus-identity[-worker][-test|-staging].service`) | krok „Szkielet repozytorium nexus-identity” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
