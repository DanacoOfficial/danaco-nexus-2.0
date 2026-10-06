# nexus-cloud/apps/web

## Cel
Moduł interfejsu Nexus Cloud (React, Vite, osadzany w powłoce Nexus Home). Szkielet pakietu `@nexus/cloud-web` z kontrolą typów i testami; ekrany dodają kolejne kroki planu.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `cloud.01` | tak |
| `package.json`, `tsconfig.json` | pakiet `@nexus/cloud-web`, skrypty `typecheck` i `test` | krok `cloud.01` | tak |
| `src/` | kod interfejsu; `api-prefix.ts` trzyma prefiks tras API | krok `cloud.01` | tak |
| `test/` | testy jednostkowe | krok `cloud.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
