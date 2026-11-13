# nexus-ai/tools

## Cel
Skrypty budowy i pakowania.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `build_artifact.py` | budowa artefaktu całej aplikacji (rozstrzygnięcie „Wydanie całej aplikacji” z `architektura-nexus.md`): koła wszystkich pakietów przestrzeni uv i interfejsy wszystkich modułów | krok „Repozytorium nexus-builder” planu builder, porządki 07.10.2026 | tak |
| `test_build_artifact.py` | testy budowy artefaktu i zakresu `[build] include` | krok „Repozytorium nexus-builder” planu builder, porządki 07.10.2026 | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
