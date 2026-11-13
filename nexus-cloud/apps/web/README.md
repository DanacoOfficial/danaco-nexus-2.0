# nexus-cloud/apps/web

## Cel
Moduł interfejsu Nexus Cloud (React, Vite, osadzany w powłoce Nexus Home). Szkielet pakietu `@nexus/cloud-web` z kontrolą typów i testami; ekrany.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `package.json`, `tsconfig.json` | pakiet `@nexus/cloud-web`, skrypty `typecheck` i `test` | danaco-official | tak |
| `src/` | kod interfejsu; `api-prefix.ts` trzyma prefiks tras API | danaco-official | tak |
| `test/` | testy jednostkowe | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
