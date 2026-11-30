<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/valkey-ecosystem

## Cel
Szablon konfiguracji instancji Valkey ekosystemu Nexus 2.0 (`produkcja` i `przedsionki`) z plikiem ACL.

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-valkey-production.env` i `apps/server/values-valkey-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `valkey.conf.template` | gniazdo uniksowe 0770, `aclfile`, limit pamięci, bez zapisu na dysk | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
