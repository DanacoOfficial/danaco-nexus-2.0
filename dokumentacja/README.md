<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# dokumentacja

## Cel
Architektura i plany wykonawcze Nexus 2.0: jeden ekosystem pod kontem użytkownika Nexus Home (aplikacje Free i usługi Premium). Jedynym repozytorium jest `DanacoGroup/danaco-nexus-2.0`; repozytoriów wewnętrznych elementów na serwerze nie ma. Wydaje się całe aplikacje (jedna aplikacja to jeden katalog `nexus-<element>`).

## Zasady czytania dokumentów
- Zapis `<element>/kod` albo `nexus-<id>/kod` oznacza katalog `nexus-<element>` repozytorium `danaco-nexus-2.0`.
- Zapis `repozytorium/<katalog>` oznacza katalog `<katalog>` repozytorium `danaco-nexus-2.0`.
- Dawne repozytoria `DanacoGroup/nexus-<id>` są zarchiwizowane i nie są źródłem kodu.
- Opisy kodu Nexusa 1.0 w dokumentach dotyczą stanu odczytanego z jego drzewa; obecny układ Nexusa 1.0 opisuje `/danaco-nexus/danaco-projects/danaco-nexus-1.0/README.md`. Nexus 2.0 nie korzysta z zasobów Nexusa 1.0.
- Zapis `/danaco/…` oznacza dawny układ katalogów serwera i nie jest ścieżką obowiązującą; obowiązujące ścieżki mają przedrostek `/danaco-nexus/`.

## Kto korzysta
Konto `danaco-official` i agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis katalogu | danaco-official | tak |
| `ZLECENIE.md` | zlecenie właściciela (wizja, struktura, wymagania); najwyższy w hierarchii źródeł | danaco-official | tak |
| `architektura-nexus.md` | architektura całego ekosystemu: składniki, rozstrzygnięcia wiążące, kontrakty wspólne (załącznik „Kontrakty wspólne — treść pełna”), porty (załącznik „Porty, konta i bazy 26 składników”), nazwy wycofane (rozdział „Kontrola zgodności dokumentacji i kodu”) | danaco-official | tak |
| `struktura-ekosystemu.md` | struktura z perspektywy użytkownika i oferty Free/Premium | danaco-official | tak |
| `plan-wykonawczy-nexus.md` | plan wykonania całości: harmonogram, kamienie, decyzje właściciela (rozdział „Decyzje właściciela”), załącznik „Oznaczenia kroków” | danaco-official | tak |
| `architektura-<składnik>.md` | architektura pojedynczego składnika (fundament, aplikacje Free, usługi Premium, `migracja`) | danaco-official | tak |
| `plan-wykonawczy-<składnik>.md` | plan wykonawczy pojedynczego składnika: kroki `<składnik>.<nn>`, zależności, kryteria, nakład; po zakończeniu budowy składnika plan usuwa się | danaco-official | tak |
| `glossary-names.md` | wiążący słownik nazw w kodzie „polska → angielska” | danaco-official | tak |
| `solutions/` | 15 rozwiązań przekrojowych `NN-rNN.md` z krokami `rNN.<nn>` | danaco-official | tak |

## Sprzątanie
Plan wykonawczy zakończonego składnika usuwa się razem z odwołaniami; architektura zostaje jako dokumentacja projektu.
