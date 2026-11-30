<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/ecosystem-units

## Cel
Szablony jednostek systemd instancji `staging` usług wspólnych ekosystemu Nexus 2.0 (Qdrant i Valkey).

## Kto korzysta
`apps/services/render.py jednostki --szablony apps/services/templates/ecosystem-units --wartosci apps/server/values-units-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-qdrant-staging.service.template` | Qdrant staging na 127.0.0.1:6345, klucz administratora przez `LoadCredential`, limity 1G/2G/512 | danaco-official | tak |
| `danaco-nexus-2-valkey-staging.service.template` | Valkey staging z plikiem ACL z kroku „Valkey z ACL na środowisko”, limity 384M/512M/64 | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
