# nexus-ai/deploy/studio

## Cel
Szablony wdrożenia procesu `studio-api` (jednostka systemd, konfiguracja); dodaje je krok „Wydanie” planu studio; wydaje się całą aplikację `nexus-ai` (rozstrzygnięcie „Wydanie całej aplikacji” z `architektura-nexus.md`).

## Kto korzysta
Platforma (`repozytorium/platforma`) i potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
