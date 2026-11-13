# nexus-home/konta/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez platformę (`platforma`).

## Kto korzysta
Platforma (`platforma`) i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `systemd/` | jednostki serwera i procesu roboczego dla produkcji, testu i przedsionka (`danaco-nexus-identity[-worker][-test|-staging].service`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
