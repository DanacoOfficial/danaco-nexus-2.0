# nexus-platform/apps/services/templates/ecosystem-units

## Cel
Szablony jednostek systemd instancji `staging` usług wspólnych ekosystemu Nexus 2.0 (Qdrant i Valkey). Leżą osobno od szablonów ns341156, bo tamte odtwarzają dzisiejszy serwer, który działa bez zmian (rozstrzygnięcie 21).

## Kto korzysta
`apps/services/render.py jednostki --szablony apps/services/templates/ecosystem-units --wartosci apps/server/values-units-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E14` | tak |
| `danaco-nexus-qdrant-staging.service.template` | Qdrant staging na 127.0.0.1:6345, klucz administratora przez `LoadCredential`, limity 1G/2G/512 | krok `platforma.E14` | tak |
| `danaco-nexus-valkey-staging.service.template` | Valkey staging z plikiem ACL z kroku `platforma.E13`, limity 384M/512M/64 | krok `platforma.E14` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
