# nexus-home/panel-konta/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników (renderuje platforma `repozytorium/platforma`).

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `postgres/roles.sql` | role `nexus_home_app`, `nexus_home_migrator` i baza środowiska (powtarzalny skrypt psql) | krok „Model danych i migracje panelu konta” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
