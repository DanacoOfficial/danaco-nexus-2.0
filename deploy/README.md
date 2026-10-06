# nexus-browser/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez `nexus-platform`.

## Kto korzysta
Potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `wydanie.sh` | budowa niezmiennego wydania serwera Sync i ustawienie etapu | krok `one.01` | tak |
| `renderuj.sh` | renderowanie jednostki systemd z szablonu | krok `one.01` | tak |
| `przedsionek.env` | wartości etapu (nazwy zmiennych bez sekretów) | krok `one.01` | tak |
| `szablony/` | szablon jednostki serwera Sync | krok `one.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
