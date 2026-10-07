# nexus-2

## Cel
Projekt i plan wykonawczy Nexus 2.0: przeorganizowanie marki Nexus w jeden ekosystem pod kontem użytkownika Nexus Home (10 aplikacji usługowych Free i 9 usług Premium), z 16 aplikacjami w repozytoriach wewnętrznych `nexus-<aplikacja>/kod` i jednym repozytorium GitHub `DanacoGroup/danaco-nexus-2.0` (`architektura-nexus.md` rozstrzygnięcia 28 i 29).

## Kto korzysta
Właściciel (decyzje, kolejność prac), konta `admin` i `agent` przy realizacji planu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `ZLECENIE.md` | zlecenie właściciela z 2026-10-03 (wizja, struktura, wymagania) | sesja `admin` e4e75c3b | tak |
| `architektura-nexus.md` | architektura całego ekosystemu: składniki, rozstrzygnięcia wiążące (rozdz. 0.4), kontrakty wspólne (zał. A), porty (zał. B), nazwy wycofane (rozdz. 18) | orkiestracja wf_617bf945-6aa, sprawdzenie i ukończenie: sesja `admin` a7cb2acc | tak |
| `struktura-ekosystemu.md` | struktura z perspektywy użytkownika i oferty Free/Premium | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-nexus.md` | plan wykonania całości: etapy, harmonogram listowy (wariant zalecany 47 stanowisk, koniec w dniu 164,5; obecny system działa dalej, przełączenie osobnym etapem), kamienie, decyzje właściciela (rozdz. 11), załącznik A z numeracją kroków | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `architektura-<składnik>.md` | architektura pojedynczego składnika (26 plików: fundament, 10 aplikacji Free, 9 usług Premium, `migracja`) | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-<składnik>.md` | plan wykonawczy pojedynczego składnika: kroki `<składnik>.<nn>`, zależności, kryteria, nakład, dni z harmonogramu | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `solutions/` | 15 rozwiązań przekrojowych `NN-rNN.md` (r01–r15) z krokami `rNN.<nn>` | orkiestracja wf_617bf945-6aa; `12-r12.md` i ujednolicenie pozostałych: sesja `admin` a7cb2acc | tak |
| `README.md` | ten opis katalogu | sesja `admin` e4e75c3b | tak |

## Sprzątanie
Opracowania cząstkowe orkiestracji (`robocze/`) usunięte 04.10.2026 za zgodą właściciela. Pozostałe pliki zostają jako dokumentacja projektu.