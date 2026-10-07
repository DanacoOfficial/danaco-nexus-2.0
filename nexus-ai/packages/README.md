# nexus-ai/packages

## Cel
Biblioteki repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `media-core/` | biblioteka `nexus-media-core` wspólna dla video i audio | krok video.01 | tak |
| `media-timeline/` | pakiet npm `@nexus/media-timeline`: typy osi czasu, zapis czasu, odwzorowanie ujęć | krok video.02 | tak |
| `imaging/` | biblioteka `nexus-imaging` | krok studio.01 | tak |
| `studio/` | moduł studio: `domain/`, `api/`, `ui/` | krok studio.01 | tak |
| `video/` | moduł video: `domain/`, `api/`, `ui/` | krok video.01 | tak |
| `audio/` | moduł audio: `domain/`, `api/`, `ui/` | krok audio.01 | tak |
| `builder/` | moduł builder: `domain/`, `api/`, `ui/` | krok builder.01 | tak |
| `workspace/` | moduł workspace: `domain/`, `api/`, `ui/` | krok workspace.01 | tak |
| `chat/`, `agent/`, `memory/`, `agents/` | moduły czatu, agenta, pamięci i własnych agentów (opisy modułów; kod powstaje w krokach planów) | szkielet modułów | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
