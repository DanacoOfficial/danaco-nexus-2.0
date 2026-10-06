# nexus-ai/contracts/media-timeline

## Cel
Kontrakt dokumentu osi czasu projektu wideo i audio (wersja schematu 1).

## Kto korzysta
Moduł video (API, edytor osi czasu), moduł audio, pakiet `@nexus/media-timeline` (typy TypeScript), eksport danych konta.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `timeline-1.json` | JSON Schema; generowany poleceniem `python -m nexus_media.timeline.schema_export contracts/media-timeline/timeline-1.json`, test porównuje go z modelem | krok video.02 | tak |
| `shot-mapping-cases.json` | wspólne przypadki odwzorowania ujęć na oś czasu; sprawdzane testami Pythona i TypeScriptu | krok video.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu; nie edytować ręcznie, plik powstaje z modelu Pydantic.
