# platforma/apps/services/templates/ecosystem-units

## Cel
Szablony jednostek systemd instancji `staging` usług wspólnych ekosystemu Nexus 2.0 (Qdrant i Valkey).

## Kto korzysta
`apps/services/render.py jednostki --szablony apps/services/templates/ecosystem-units --wartosci apps/server/values-units-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `danaco-nexus-2-qdrant-staging.service.template` | Qdrant staging na 127.0.0.1:6345, klucz administratora przez `LoadCredential`, limity 1G/2G/512 | krok „Qdrant przedsionków 6345 i tokeny” | tak |
| `danaco-nexus-2-valkey-staging.service.template` | Valkey staging z plikiem ACL z kroku „Valkey z ACL na środowisko”, limity 384M/512M/64 | krok „Qdrant przedsionków 6345 i tokeny” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
