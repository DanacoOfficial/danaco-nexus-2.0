# nexus-home — repozytorium główne Nexus 2.0

## Cel
Cały ekosystem Nexus 2.0 w jednym drzewie: 26 aplikacji i usług, każda jako osobne repozytorium (podmoduł git), pogrupowane w cztery warstwy. Pełny kod pobiera jedno polecenie: `git clone --recurse-submodules https://github.com/DanacoGroup/nexus-home.git`.

Obecny system (`danaco-nexus.pl`, repozytorium `danaco-nexus`) działa dalej bez zmian i nie jest częścią tego drzewa.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis repozytorium | orkiestracja Nexus 2.0 | tak |
| `.gitmodules` | lista repozytoriów składników | git | tak |
| `foundation/` | fundament: `home` (Nexus Home), `identity`, `platform`, `billing`, `design`, `website` | orkiestracja Nexus 2.0 | tak |
| `free/` | 10 aplikacji Free: `mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search` | orkiestracja Nexus 2.0 | tak |
| `premium/` | Agent Nexus i 8 usług Premium: `agent`, `ai`, `memory`, `workspace`, `agents`, `builder`, `studio`, `video`, `audio` | orkiestracja Nexus 2.0 | tak |
| `clients/` | aplikacja „Nexus” na telefon (`mobile`) i komputer (`desktop`) | orkiestracja Nexus 2.0 | tak |

`free/one` (istniejące repozytorium `nexus-one`, przeglądarka testerów) śledzi gałąź `nexus-2`; jego `main` zostaje bez zmian do etapu przełączenia.

## Sprzątanie
Zawartość zarządzana przez git.

## Dokumentacja
Architektura i plany: `/danaco/nexus/materialy/nexus-2/` (plan główny `plan-wykonawczy-nexus.md`).
