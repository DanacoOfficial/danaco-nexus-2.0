<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/ai-imaging/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# packages/ai-imaging

## Cel
Biblioteka `nexus-imaging`: deterministyczna obróbka obrazów (OpenCV, NumPy, Pillow) bez modeli i bez programów serwera. Ten sam obraz i parametry dają ten sam wynik bajt w bajt.

## Kto korzysta
Moduł studio (operacje `crop`, `rotate`, `resize`, `adjust`, `retouch_portrait`, `erase_simple`, `background_replace`, `convert`, `metadata_strip`, podgląd) oraz pozostałe moduły nexus-ai (miniatura i analiza załącznika). Aplikacje Free jej nie deklarują.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-imaging`, zależności: numpy, opencv-python-headless, pillow, pillow-heif | danaco-official | tak |
| `src/nexus_imaging/analysis.py` | metryki jakości obrazu i wnioski słowne | danaco-official | tak |
| `src/nexus_imaging/adjust.py` | balans bieli, poziomy, ekspozycja, cienie i światła, kontrast lokalny, nasycenie, temperatura, ostrość, odszumianie | danaco-official | tak |
| `src/nexus_imaging/geometry.py` | kadr, obrót, skala, proporcje, prostowanie pionów, wykrywanie i prostowanie dokumentu | danaco-official | tak |
| `src/nexus_imaging/retouch.py` | maska skóry, wygładzenie, retusz portretu | danaco-official | tak |
| `src/nexus_imaging/compose.py` | tło: kolor, gradient, obraz, rozmycie | danaco-official | tak |
| `src/nexus_imaging/inpaint.py` | gumka (cv2.inpaint), maska z prostokątów | danaco-official | tak |
| `src/nexus_imaging/formats.py` | otwieranie (w tym HEIC i AVIF), kodowanie, konwersja, miniatura, usuwanie metadanych | danaco-official | tak |
| `src/nexus_imaging/limits.py` | limity pikseli i masek, dekodowanie maski z data URL | danaco-official | tak |
| `src/nexus_imaging/document.py` | pomiary skanu: szum, pochylenie, tło, krawędzie skanera | danaco-official | tak |
| `src/nexus_imaging/scan.py` | czyszczenie skanu dokumentu | danaco-official | tak |
| `src/nexus_imaging/arrays.py`, `errors.py` | konwersje Pillow i OpenCV, wyjątki | danaco-official | tak |
| `tests/` | testy: funkcje, brak modeli, niezależność od modułu studio, determinizm 12 operacji | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Test pokrycia: `uv run pytest packages/imaging --cov` (próg 90% w `pyproject.toml` w korzeniu).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
