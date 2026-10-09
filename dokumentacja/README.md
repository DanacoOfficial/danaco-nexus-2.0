# dokumentacja

## Cel
Projekt i plan wykonawczy Nexus 2.0: jeden ekosystem pod kontem użytkownika Nexus Home (aplikacje Free i usługi Premium). Układ projektu i repozytoriów wyznacza rozstrzygnięcie 28 w `architektura-nexus.md`: każda aplikacja ma repozytorium wewnętrzne `<element>/kod`, a jedynym repozytorium GitHub jest `DanacoGroup/danaco-nexus-2.0`; wydaje się całe aplikacje (rozstrzygnięcie 29). Dawne nazwy repozytoriów `nexus-<id>` w dokumentach czyta się według rozstrzygnięcia 28 pkt 4.

## Kto korzysta
Właściciel (decyzje, kolejność prac), konta `admin` i `agent` przy realizacji planu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis katalogu | sesja `admin` e4e75c3b | tak |
| `ZLECENIE.md` | zlecenie właściciela z 2026-10-03 (wizja, struktura, wymagania) | sesja `admin` e4e75c3b | tak |
| `architektura-nexus.md` | architektura całego ekosystemu: składniki, rozstrzygnięcia wiążące (rozdz. 0.4), kontrakty wspólne (zał. A), porty (zał. B), nazwy wycofane (rozdz. 18) | orkiestracja wf_617bf945-6aa, sprawdzenie i ukończenie: sesja `admin` a7cb2acc | tak |
| `struktura-ekosystemu.md` | struktura z perspektywy użytkownika i oferty Free/Premium | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-nexus.md` | plan wykonania całości: etapy, harmonogram, kamienie, decyzje właściciela (rozdz. 11), załącznik A z numeracją kroków | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `architektura-<składnik>.md` | architektura pojedynczego składnika (26 plików: fundament, aplikacje Free, usługi Premium, `migracja`) | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-<składnik>.md` | plan wykonawczy pojedynczego składnika: kroki `<składnik>.<nn>`, zależności, kryteria, nakład | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `glossary-names.md` | wiążący słownik nazw w kodzie „polska → angielska” (rozstrzygnięcie 26) | orkiestracja Nexus 2.0 | tak |
| `solutions/` | 15 rozwiązań przekrojowych `NN-rNN.md` (r01–r15) z krokami `rNN.<nn>` | orkiestracja wf_617bf945-6aa; `12-r12.md` i ujednolicenie pozostałych: sesja `admin` a7cb2acc | tak |
| `obszary/` | opisy obszarów bez elementu z kodem (szkielety dawnych `nexus-content`, `nexus-environments`, `nexus-marketing`, `nexus-models`, `nexus-operations`); opis w `obszary/README.md` | sesja `admin` 3c1783df | tak |

## Sprzątanie
Opracowania cząstkowe orkiestracji (`robocze/`) usunięte 04.10.2026 za zgodą właściciela. Pozostałe pliki zostają jako dokumentacja projektu.
