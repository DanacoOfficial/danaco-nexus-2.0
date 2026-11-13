# nexus-cloud/apps/web

## Cel
Moduł interfejsu Nexus Cloud (React, Vite, osadzany w powłoce Nexus Home). Szkielet pakietu `@nexus/cloud-web` z kontrolą typów i testami; ekrany dodają kolejne kroki planu.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” | tak |
| `package.json`, `tsconfig.json` | pakiet `@nexus/cloud-web`, skrypty `typecheck` i `test` | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” | tak |
| `src/` | kod interfejsu; `api-prefix.ts` trzyma prefiks tras API | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” | tak |
| `test/` | testy jednostkowe | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
