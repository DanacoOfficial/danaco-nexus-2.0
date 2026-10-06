# nexus-browser/apps

## Cel
Każdy osobno budowany program repozytorium: interfejs `web`, usługa HTTP `api`, proces roboczy `worker` i inne. Jeden program to jeden katalog z własnym `package.json` albo `pyproject.toml`.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `browser/` | nakładka na Chromium (łatki, kod `//nexus`, skrypty budowy, testy E2E) | krok `one.01` | tak |
| `sync-server/` | serwer protokołu Chromium Sync (NestJS), wyłącznie tryb Sync | kroki `one.01`, `one.02` | tak |
| `update-server/` | serwer aktualizacji Omaha 4 (Go) | krok `one.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
