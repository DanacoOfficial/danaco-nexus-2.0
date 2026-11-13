# nexus-ai/packages

## Cel
Biblioteki repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `media-core/` | biblioteka `nexus-media-core` wspólna dla video i audio | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `media-timeline/` | pakiet npm `@nexus/media-timeline`: typy osi czasu, zapis czasu, odwzorowanie ujęć | krok „nexus_media.timeline” planu video | tak |
| `imaging/` | biblioteka `nexus-imaging` | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `studio/` | moduł studio: `domain/`, `api/`, `ui/` | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `video/` | moduł video: `domain/`, `api/`, `ui/` | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `audio/` | moduł audio: `domain/`, `api/`, `ui/` | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `builder/` | moduł builder: `domain/`, `api/`, `ui/` | krok „Repozytorium nexus-builder” planu builder | tak |
| `workspace/` | moduł workspace: `domain/`, `api/`, `ui/` | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `chat/`, `agent/`, `memory/`, `agents/` | moduły czatu, agenta, pamięci i własnych agentów (opisy modułów; kod powstaje w krokach planów) | szkielet modułów | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
