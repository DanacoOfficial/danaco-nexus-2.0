# nexus-platform/apps/services/templates/qdrant-ecosystem

## Cel
Szablon konfiguracji instancji Qdrant ekosystemu Nexus 2.0 (`production` na 6335/6336 i `staging` na 6345/6346) z `jwt_rbac: true`. Leży osobno od `../configs/`, bo tamte szablony odtwarzają dzisiejszy serwer ns341156, który działa bez zmian (rozstrzygnięcie 21).

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-qdrant-production.env` i `apps/server/values-qdrant-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E14` | tak |
| `config.yaml.template` | pętla zwrotna, porty instancji, katalogi danych, `jwt_rbac: true`, bez klucza w pliku | krok `platforma.E14` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
