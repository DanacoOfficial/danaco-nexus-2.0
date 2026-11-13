# nexus-home/konta/apps

## Cel
Każdy osobno budowany program repozytorium: interfejs `web`, usługa HTTP `api`, proces roboczy `worker` i inne. Jeden program to jeden katalog z własnym `package.json` albo `pyproject.toml`.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `api/` | pakiet `nexus-identity-api`: serwer HTTP (porty publiczny i wewnętrzny), proces roboczy, migracje Alembic; kod w `src/nexus_identity/` | krok „Szkielet repozytorium nexus-identity” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
