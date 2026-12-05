<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# docs

## Cel
Architektura, rozstrzygnięcia i procedury Nexus 2.0: jeden ekosystem pod kontem użytkownika Nexus Home (aplikacje Free i usługi Premium). Dokumentacja opisuje stan docelowy i plan jego budowy; kod aplikacji, usług i pakietów leży w `apps/`, `services/` i `packages/` tego repozytorium.

## Zasady czytania dokumentów
- Nazwy składników w dokumentach (`nexus-<id>`) oznaczają produkty; ich kod leży w katalogach składników: `apps/<nazwa>`, `services/<nazwa>`, `packages/<nazwa>` (wykaz w `README.md` w korzeniu).
- Zapis `<id>/kod` oznacza kod składnika w tych katalogach.
- Opisy kodu Nexusa 1.0 dotyczą stanu odczytanego z jego drzewa; Nexus 2.0 nie korzysta z jego zasobów.
- Ścieżki w dokumentach są względne wobec korzenia repozytorium.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `architecture/product-vision.md` | zlecenie właściciela (wizja, struktura, wymagania); najwyższy w hierarchii źródeł |
| `architecture/overview.md` | architektura całego ekosystemu: składniki, rozstrzygnięcia wiążące, kontrakty wspólne, nazwy wycofane |
| `architecture/ecosystem-structure.md` | struktura z perspektywy użytkownika i oferty Free/Premium |
| `architecture/<składnik>.md` | architektura pojedynczego składnika (fundament, aplikacje Free, usługi Premium) |
| `architecture/<składnik>/` | dokumenty składnika uzupełniające architekturę (np. `one/`, `design/`, `billing/`) |
| `architecture/plans/` | plany wykonawcze: `overview.md` (całość: harmonogram, kamienie, decyzje właściciela) i `<składnik>.md` (kroki, zależności, kryteria, nakład); plan zakończonego składnika usuwa się razem z odwołaniami |
| `architecture/planned-apps/` | aplikacje planowane, bez kodu |
| `architecture/naming-glossary.md` | wiążący słownik nazw w kodzie „polska → angielska” |
| `adr/` | rozstrzygnięcia przekrojowe `NNNN-<temat>.md` oraz decyzje składników (`adr/one/`, `adr/design/`) |
| `runbooks/` | procedury operacyjne składników (`runbooks/<składnik>/`) |
