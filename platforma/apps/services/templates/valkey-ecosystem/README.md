# nexus-platform/apps/services/templates/valkey-ecosystem

## Cel
Szablon konfiguracji instancji Valkey ekosystemu Nexus 2.0 (`produkcja` i `przedsionki`) z plikiem ACL. Leży osobno od `../configs/`, bo tamte szablony odtwarzają dzisiejszy serwer ns341156, który działa bez zmian (rozstrzygnięcie 21).

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-valkey-production.env` i `apps/server/values-valkey-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E13` | tak |
| `valkey.conf.template` | gniazdo uniksowe 0770, `aclfile`, limit pamięci, bez zapisu na dysk | krok `platforma.E13` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
