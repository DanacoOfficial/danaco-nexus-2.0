# nexus-ai/deploy

## Cel
Szablony jednostek i wpis rejestru składników.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `systemd/` | jednostki procesów modułu builder (API, hosting, proces roboczy) dla produkcji i staging | krok „Repozytorium nexus-builder” planu builder | tak |
| `video/` | szablony wdrożenia modułu video | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `audio/` | szablony wdrożenia modułu audio | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `studio/` | szablony wdrożenia procesu `studio-api` | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
