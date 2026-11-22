<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/qdrant-ecosystem

## Cel
Szablon konfiguracji instancji Qdrant ekosystemu Nexus 2.0 (`production` na 6355/6356 i `staging` na 6345/6346) z `jwt_rbac: true`.

## Kto korzysta
`apps/services/render.py konfiguracja` z plikami wartości `apps/server/values-qdrant-production.env` i `apps/server/values-qdrant-staging.env`, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `config.yaml.template` | pętla zwrotna, porty instancji, katalogi danych, `jwt_rbac: true`, bez klucza w pliku | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
