# nexus-one/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez `deploy/renderuj.sh` (do kroku „Jednostki, konto i porty na platformie”, potem platforma `repozytorium/platforma`).

## Kto korzysta
Wydanie serwera Sync (`deploy/wydanie.sh`), platforma Nexus 2.0 od kroku „Jednostki, konto i porty na platformie”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `wydanie.sh` | budowa niezmiennego wydania serwera Sync i ustawienie etapu | krok „Przebudowa repozytorium nexus-one” | tak |
| `renderuj.sh` | renderowanie jednostki systemd z szablonu | krok „Przebudowa repozytorium nexus-one” | tak |
| `przedsionek.env` | wartości etapu (nazwy zmiennych bez sekretów) | krok „Przebudowa repozytorium nexus-one” | tak |
| `szablony/` | szablon jednostki serwera Sync | krok „Przebudowa repozytorium nexus-one” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
