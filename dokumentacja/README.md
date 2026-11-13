# dokumentacja

## Cel
Projekt i plan wykonawczy Nexus 2.0: jeden ekosystem pod kontem użytkownika Nexus Home (aplikacje Free i usługi Premium). Układ projektu i repozytoriów wyznacza rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0” w `architektura-nexus.md`: każda aplikacja ma repozytorium wewnętrzne `<element>/kod`, a jedynym repozytorium GitHub jest `DanacoGroup/danaco-nexus-2.0`; wydaje się całe aplikacje (rozstrzygnięcie „Wydanie całej aplikacji”). Dawne nazwy repozytoriów `nexus-<id>` w dokumentach czyta się według rozstrzygnięcia „Układ projektu i repozytoriów Nexus 2.0”, punkt o zarchiwizowanych dawnych repozytoriach `DanacoGroup/nexus-<id>`.

## Kto korzysta
Właściciel (decyzje, kolejność prac), konta `admin` i `agent` przy realizacji planu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis katalogu | sesja `admin` e4e75c3b | tak |
| `ZLECENIE.md` | zlecenie właściciela z 2026-10-03 (wizja, struktura, wymagania) | sesja `admin` e4e75c3b | tak |
| `architektura-nexus.md` | architektura całego ekosystemu: składniki, rozstrzygnięcia wiążące (rozdział „Rozstrzygnięcia wiążące (2026-10-04)”), kontrakty wspólne (załącznik „Kontrakty wspólne — treść pełna”), porty (załącznik „Porty, konta i bazy 26 składników”), nazwy wycofane (rozdział „Kontrola zgodności dokumentacji i kodu”) | orkiestracja wf_617bf945-6aa, sprawdzenie i ukończenie: sesja `admin` a7cb2acc | tak |
| `struktura-ekosystemu.md` | struktura z perspektywy użytkownika i oferty Free/Premium | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-nexus.md` | plan wykonania całości: etapy, harmonogram, kamienie, decyzje właściciela (rozdział „Decyzje właściciela”), załącznik „Oznaczenia kroków” z numeracją kroków | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `architektura-<składnik>.md` | architektura pojedynczego składnika (26 plików: fundament, aplikacje Free, usługi Premium, `migracja`) | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `plan-wykonawczy-<składnik>.md` | plan wykonawczy pojedynczego składnika: kroki `<składnik>.<nn>`, zależności, kryteria, nakład | orkiestracja wf_617bf945-6aa, sesja `admin` a7cb2acc | tak |
| `glossary-names.md` | wiążący słownik nazw w kodzie „polska → angielska” (rozstrzygnięcie „Nazwy w kodzie i układ wnętrza repozytoriów (05.10.2026, standard katalogów)”) | orkiestracja Nexus 2.0 | tak |
| `solutions/` | 15 rozwiązań przekrojowych `NN-rNN.md` (od tematu „Jednolite logowanie i tożsamość” do tematu „Wsparcie i eksploatacja”) z krokami `rNN.<nn>` | orkiestracja wf_617bf945-6aa; `12-r12.md` i ujednolicenie pozostałych: sesja `admin` a7cb2acc | tak |

## Sprzątanie
Opracowania cząstkowe orkiestracji (`robocze/`) usunięte 04.10.2026 za zgodą właściciela. Pozostałe pliki zostają jako dokumentacja projektu.
