# nexus-ai/packages/media-core

## Cel
Biblioteka `nexus-media-core` (pakiet `nexus_media`) wspólna dla modułów video i audio; podpakiety (oś czasu, graf ffmpeg, napisy) dodają kolejne kroki planu video.

## Kto korzysta
Moduły video i audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-media-core` | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `src/nexus_media/` | kod biblioteki | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `src/nexus_media/timeline/` | oś czasu: model, walidacja, JSON Schema, odwzorowanie ujęć | krok „nexus_media.timeline” planu video | tak |
| `src/nexus_media/frames/` | render klatek strony HTML przez bezgłowy Chrome: protokół strony, `renderer.mjs` (Playwright, N stron równolegle), znacznik `ready`, przypięta wersja chrome w `chrome-version.json` | krok „nexus_media.frames” planu video | tak |
| `src/nexus_media/ffmpeg/` | graf montażu ffmpeg: ujęcia, przejścia, napisy, audio, głośność, presety, polecenia | krok „nexus_media.ffmpeg” planu video | tak |
| `src/nexus_media/local_runner.py` | lokalne uruchamianie ffmpeg w testach | krok „nexus_media.ffmpeg” planu video | tak |
| `src/nexus_media/models/` | modele SQLAlchemy schematów `media` i `app` | krok „Schemat media” planu video | tak |
| `tests/` | testy biblioteki | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `tests/frames/` | testy renderu klatek; testy z chrome wymagają `chrome`, `node` i Playwright (zmienne `NEXUS_CHROME_PATH`, `NEXUS_NODE_PATH`, `NEXUS_PLAYWRIGHT_MODULES`), bez nich są pomijane | krok „nexus_media.frames” planu video | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
