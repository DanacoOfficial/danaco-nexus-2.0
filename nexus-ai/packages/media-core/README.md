<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/media-core

## Cel
Biblioteka `nexus-media-core` (pakiet `nexus_media`) wspólna dla modułów video i audio; podpakiety (oś czasu, graf ffmpeg, napisy).

## Kto korzysta
Moduły video i audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-media-core` | danaco-official | tak |
| `src/nexus_media/` | kod biblioteki | danaco-official | tak |
| `src/nexus_media/timeline/` | oś czasu: model, walidacja, JSON Schema, odwzorowanie ujęć | danaco-official | tak |
| `src/nexus_media/frames/` | render klatek strony HTML przez bezgłowy Chrome: protokół strony, `renderer.mjs` (Playwright, N stron równolegle), znacznik `ready`, przypięta wersja chrome w `chrome-version.json` | danaco-official | tak |
| `src/nexus_media/ffmpeg/` | graf montażu ffmpeg: ujęcia, przejścia, napisy, audio, głośność, presety, polecenia | danaco-official | tak |
| `src/nexus_media/local_runner.py` | lokalne uruchamianie ffmpeg w testach | danaco-official | tak |
| `src/nexus_media/models/` | modele SQLAlchemy schematów `media` i `app` | danaco-official | tak |
| `tests/` | testy biblioteki | danaco-official | tak |
| `tests/frames/` | testy renderu klatek; testy z chrome wymagają `chrome`, `node` i Playwright (zmienne `NEXUS_CHROME_PATH`, `NEXUS_NODE_PATH`, `NEXUS_PLAYWRIGHT_MODULES`), bez nich są pomijane | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
