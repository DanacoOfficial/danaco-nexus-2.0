# nexus-identity/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez `nexus-platform`.

## Kto korzysta
Potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `systemd/` | jednostki serwera i procesu roboczego dla produkcji, testu i przedsionka (`danaco-nexus-identity[-worker][-test|-staging].service`) | krok `tozsamosc.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
