# nexus-home/plany-i-platnosci/deploy

## Cel
Szablony jednostek i wpis rejestru składników.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `systemd/` | szablony jednostek `danaco-nexus-billing` (API, porty HTTP i wewnętrzny) i `danaco-nexus-billing-webhooks`; symbole `@NAZWA@` podstawia renderer platformy, a `@TARGET@`, `@APP_ROLE@`, `@SECRETS_DIR@`, `@CONFIG_FILE@`, `@HTTP_PORT@`, `@INTERNAL_PORT@`, `@WEBHOOKS_PORT@`, `@OOM_POLICY@` dostarcza wpis rejestru składników | krok „Szkielet nexus-billing” | tak |
| `postgres/roles.sql` | role `_app` i `_migrator` oraz baza środowiska; powtarzalny skrypt psql z parametrami `database`, `app_role`, `migrator_role` | krok „Szkielet nexus-billing” | tak |
| `secrets.json` | manifest sekretów: nazwa pliku, identyfikator poświadczenia, przeznaczenie, wzorzec wartości, okres rotacji i jednostki, które je ładują | kroki „Szkielet nexus-billing” i „Sekrety usługi płatności” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
