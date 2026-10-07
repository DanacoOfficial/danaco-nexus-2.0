# nexus-home/konta/packages

## Cel
Biblioteki repozytorium: klienci API, komponenty i logika współdzielona. Jedna odpowiedzialność na pakiet, własne testy, publiczne API przez jeden plik wejścia.

## Kto korzysta
Autorzy składnika, programy z `apps/`, repozytoria korzystające z pakietów wewnętrznych.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
