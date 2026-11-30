<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/plany-i-platnosci/deploy

## Cel
Szablony jednostek i wpis rejestru składników.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `systemd/` | szablony jednostek `danaco-nexus-billing` (API, porty HTTP i wewnętrzny) i `danaco-nexus-billing-webhooks`; symbole `@NAZWA@` podstawia renderer platformy, a `@TARGET@`, `@APP_ROLE@`, `@SECRETS_DIR@`, `@CONFIG_FILE@`, `@HTTP_PORT@`, `@INTERNAL_PORT@`, `@WEBHOOKS_PORT@`, `@OOM_POLICY@` dostarcza wpis rejestru składników | danaco-official | tak |
| `postgres/roles.sql` | role `_app` i `_migrator` oraz baza środowiska; powtarzalny skrypt psql z parametrami `database`, `app_role`, `migrator_role` | danaco-official | tak |
| `secrets.json` | manifest sekretów: nazwa pliku, identyfikator poświadczenia, przeznaczenie, wzorzec wartości, okres rotacji i jednostki, które je ładują | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
