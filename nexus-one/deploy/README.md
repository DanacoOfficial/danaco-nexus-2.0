# nexus-one/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez `deploy/renderuj.sh` (do kroku `one.04`, potem platforma `repozytorium/platforma`).

## Kto korzysta
Wydanie serwera Sync (`deploy/wydanie.sh`), platforma Nexus 2.0 od kroku `one.04`.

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
