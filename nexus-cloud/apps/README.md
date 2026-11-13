# nexus-cloud/apps

## Cel
Każdy osobno budowany program repozytorium: interfejs `web`, usługa HTTP `api`, proces roboczy `worker` i inne. Jeden program to jeden katalog z własnym `package.json` albo `pyproject.toml`.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `api/` | usługa API Nexus Cloud | danaco-official | tak |
| `web/` | moduł interfejsu Nexus Cloud | danaco-official | tak |
| `nextcloud/` | instancja Nextcloud składnika | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
