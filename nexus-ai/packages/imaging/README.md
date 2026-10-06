# nexus-ai/packages/imaging

## Cel
Biblioteka `nexus-imaging`: deterministyczna obróbka obrazów (OpenCV, NumPy, Pillow) bez modeli i bez programów serwera. Ten sam obraz i parametry dają ten sam wynik bajt w bajt.

## Kto korzysta
Moduł studio (operacje `crop`, `rotate`, `resize`, `adjust`, `retouch_portrait`, `erase_simple`, `background_replace`, `convert`, `metadata_strip`, podgląd) oraz pozostałe moduły nexus-ai (miniatura i analiza załącznika). Aplikacje Free jej nie deklarują.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-imaging`, zależności: numpy, opencv-python-headless, pillow, pillow-heif | krok studio.01, studio.02 | tak |
| `src/nexus_imaging/analysis.py` | metryki jakości obrazu i wnioski słowne | krok studio.02 | tak |
| `src/nexus_imaging/adjust.py` | balans bieli, poziomy, ekspozycja, cienie i światła, kontrast lokalny, nasycenie, temperatura, ostrość, odszumianie | krok studio.02 | tak |
| `src/nexus_imaging/geometry.py` | kadr, obrót, skala, proporcje, prostowanie pionów, wykrywanie i prostowanie dokumentu | krok studio.02 | tak |
| `src/nexus_imaging/retouch.py` | maska skóry, wygładzenie, retusz portretu | krok studio.02 | tak |
| `src/nexus_imaging/compose.py` | tło: kolor, gradient, obraz, rozmycie | krok studio.02 | tak |
| `src/nexus_imaging/inpaint.py` | gumka (cv2.inpaint), maska z prostokątów | krok studio.02 | tak |
| `src/nexus_imaging/formats.py` | otwieranie (w tym HEIC i AVIF), kodowanie, konwersja, miniatura, usuwanie metadanych | krok studio.02 | tak |
| `src/nexus_imaging/limits.py` | limity pikseli i masek, dekodowanie maski z data URL | krok studio.02 | tak |
| `src/nexus_imaging/document.py` | pomiary skanu: szum, pochylenie, tło, krawędzie skanera | krok studio.02 | tak |
| `src/nexus_imaging/scan.py` | czyszczenie skanu dokumentu | krok studio.02 | tak |
| `src/nexus_imaging/arrays.py`, `errors.py` | konwersje Pillow i OpenCV, wyjątki | krok studio.02 | tak |
| `tests/` | testy: funkcje, brak modeli, niezależność od modułu studio, determinizm 12 operacji | krok studio.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Test pokrycia: `uv run pytest packages/imaging --cov` (próg 90% w `pyproject.toml` w korzeniu).
