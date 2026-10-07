# nexus-ai/packages/media-core

## Cel
Biblioteka `nexus-media-core` (pakiet `nexus_media`) wspólna dla modułów video i audio; podpakiety (oś czasu, graf ffmpeg, napisy) dodają kolejne kroki planu video.

## Kto korzysta
Moduły video i audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-media-core` | krok video.01 | tak |
| `src/nexus_media/` | kod biblioteki | krok video.01 | tak |
| `src/nexus_media/timeline/` | oś czasu: model, walidacja, JSON Schema, odwzorowanie ujęć | krok video.02 | tak |
| `src/nexus_media/frames/` | render klatek strony HTML przez bezgłowy Chrome: protokół strony, `renderer.mjs` (Playwright, N stron równolegle), znacznik `ready`, przypięta wersja chrome w `chrome-version.json` | krok video.05 | tak |
| `src/nexus_media/ffmpeg/` | graf montażu ffmpeg: ujęcia, przejścia, napisy, audio, głośność, presety, polecenia | krok video.04 | tak |
| `src/nexus_media/local_runner.py` | lokalne uruchamianie ffmpeg w testach | krok video.04 | tak |
| `src/nexus_media/models/` | modele SQLAlchemy schematów `media` i `app` | krok video.03 | tak |
| `tests/` | testy biblioteki | krok video.01 | tak |
| `tests/frames/` | testy renderu klatek; testy z chrome wymagają `chrome`, `node` i Playwright (zmienne `NEXUS_CHROME_PATH`, `NEXUS_NODE_PATH`, `NEXUS_PLAYWRIGHT_MODULES`), bez nich są pomijane | krok video.05 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
