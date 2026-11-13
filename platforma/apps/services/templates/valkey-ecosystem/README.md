# platforma/apps/services/templates/valkey-ecosystem

## Cel
Szablon konfiguracji instancji Valkey ekosystemu Nexus 2.0 (`produkcja` i `przedsionki`) z plikiem ACL.

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-valkey-production.env` i `apps/server/values-valkey-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Valkey z ACL na środowisko” | tak |
| `valkey.conf.template` | gniazdo uniksowe 0770, `aclfile`, limit pamięci, bez zapisu na dysk | krok „Valkey z ACL na środowisko” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
