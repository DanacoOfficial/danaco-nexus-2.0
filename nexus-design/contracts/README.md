# nexus-design/contracts

## Cel
Kopie kontraktów platformy, na których opiera się powłoka `@nexus/design-shell`: schemat `ShellContext` v1 z plikami wzorcowymi, katalog problemów RFC 9457 i schemat deklaracji punktów rozszerzeń. Galeria i testy walidują nimi odpowiedzi atrapy BFF, a test kontraktowy sprawdza `extensions/premium.json`.

## Kto korzysta
Testy i galeria `nexus-design` (`apps/gallery`, `packages/shell`), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „@nexus/design-shell” | tak |
| `shell-context.schema.json` | schemat `ShellContext` v1 (kopia z `repozytorium/umowy/contracts/shell-context.schema.json`) | krok „@nexus/design-shell” | tak |
| `shell-context/valid/*.json` | konteksty poprawne: Free, próbne, niepotwierdzone, Premium, członek Business, rozliczenia niedostępne | krok „@nexus/design-shell” | tak |
| `shell-context/invalid/*.json` | konteksty odrzucane przez schemat | krok „@nexus/design-shell” | tak |
| `problems.json` | katalog typów problemów (`wymagany-premium`, `limit-planu`, …) | krok „@nexus/design-shell” | tak |
| `premium-extensions.schema.json` | schemat pliku `extensions/premium.json` aplikacji | krok „@nexus/design-shell” | tak |

Źródłem prawdy jest `repozytorium/umowy/contracts/` (przykłady kontekstu leżą tam w `shell-context/fixtures/{valid,invalid}`, schemat rozszerzeń w `extensions/premium-extensions.schema.json`); pliki kopiuje się bez zmian (są w `.prettierignore`), a rozbieżność poprawia się przez ponowne skopiowanie.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
