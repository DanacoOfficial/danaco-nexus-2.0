# nexus-one/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników, renderowane przez `deploy/renderuj.sh` (do kroku „Jednostki, konto i porty na platformie”, potem platforma `platforma`).

## Kto korzysta
Wydanie serwera Sync (`deploy/wydanie.sh`), platforma Nexus 2.0 od kroku „Jednostki, konto i porty na platformie”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `wydanie.sh` | budowa niezmiennego wydania serwera Sync i ustawienie etapu | danaco-official | tak |
| `renderuj.sh` | renderowanie jednostki systemd z szablonu | danaco-official | tak |
| `przedsionek.env` | wartości etapu (nazwy zmiennych bez sekretów) | danaco-official | tak |
| `szablony/` | szablon jednostki serwera Sync | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
