# nexus-one/apps

## Cel
Osobno budowane programy Nexus One: przeglądarka, serwer Sync i serwer aktualizacji. Jeden program to jeden katalog.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `browser/` | nakładka na Chromium (łatki, kod `//nexus`, skrypty budowy, testy E2E) | krok „Przebudowa repozytorium nexus-one” | tak |
| `sync-server/` | serwer protokołu Chromium Sync (NestJS), wyłącznie tryb Sync | kroki „Przebudowa repozytorium nexus-one” i „Wydzielenie serwera Sync z nexus-account” | tak |
| `update-server/` | serwer aktualizacji Omaha 4 (Go) | krok „Przebudowa repozytorium nexus-one” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
