# nexus-platform/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `pipeline/` | potok wydań: pakiet `nexus_releases` (kanały, blokady, wersje, sprzątanie) | krok `platforma.W03` | tak |
| `server/` | instalator serwera: programy, konta, sekrety, ustawienia, Valkey ACL, konta potoku | kroki `platforma.E11`, `E13`, `E16`, `E29` | tak |
| `services/` | rejestr składników `components.json` i renderery jednostek oraz plików usług | krok `platforma.E10` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
