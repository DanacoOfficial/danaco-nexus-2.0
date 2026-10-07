# nexus-ai/deploy

## Cel
Szablony jednostek i wpis rejestru składników.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `systemd/` | jednostki procesów modułu builder (API, hosting, proces roboczy) dla produkcji i staging | builder.01 | tak |
| `video/` | szablony wdrożenia modułu video | krok video.01 | tak |
| `audio/` | szablony wdrożenia modułu audio | krok audio.01 | tak |
| `studio/` | szablony wdrożenia procesu `studio-api` | krok studio.01 | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
