# nexus-platform/uslugi/szablony/valkey-ekosystem

## Cel
Szablon konfiguracji instancji Valkey ekosystemu Nexus 2.0 (`produkcja` i `przedsionki`) z plikiem ACL. Leży osobno od `../konfiguracje/`, bo tamte szablony odtwarzają dzisiejszy serwer ns341156, który działa bez zmian (rozstrzygnięcie 21).

## Kto korzysta
`uslugi/renderuj.py konfiguracja` z plikami wartości `serwer/wartosci-valkey-produkcja.env` i `serwer/wartosci-valkey-przedsionki.env`, testy w `testy/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E13` | tak |
| `valkey.conf.szablon` | gniazdo uniksowe 0770, `aclfile`, limit pamięci, bez zapisu na dysk | krok `platforma.E13` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
