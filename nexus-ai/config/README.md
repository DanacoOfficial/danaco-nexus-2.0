# nexus-ai/config

## Cel
Dane deklaratywne bez kodu.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `builder.env.example` | wzór zmiennych środowiska procesów i migracji modułu builder (bez wartości tajnych) | krok „Repozytorium nexus-builder” planu builder, naprawa kontroli jakości | tak |
| `workspace.env.example` | wzór zmiennych środowiska procesu i migracji modułu workspace (bez wartości tajnych) | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace, naprawa kontroli jakości | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
