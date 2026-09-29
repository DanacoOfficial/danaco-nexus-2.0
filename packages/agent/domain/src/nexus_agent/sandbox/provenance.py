"""Oznaczanie treści generowanych: znacznik IPTC ``DigitalSourceType`` w wynikach programów.

Obraz, wideo i dźwięk z modelu to treść wygenerowana przez AI (AI Act, art. 50 ust. 2):
powinna nieść w pliku informację o pochodzeniu, czytelną maszynowo. Etap 1 (ten moduł):
wyniki ``run_program`` z programów generatywnych dostają znacznik IPTC
``trainedAlgorithmicMedia`` —

- obraz i wideo (PNG, JPEG, WebP, TIFF, GIF, AVIF, HEIC, JXL, MP4, MOV, M4A): XMP
  ``Iptc4xmpExt:DigitalSourceType`` przez ``exiftool``;
- dźwięk (WAV, MP3, FLAC, OGG, Opus), którego ``exiftool`` nie zapisuje: znacznik
  ``DigitalSourceType`` (MP3 — ramka ID3 TXXX, FLAC/OGG — komentarz Vorbis) i komentarz
  z tą samą informacją (WAV — pole ICMT) przez ``ffmpeg`` bez przekodowania.

Etap 2 — podpisany manifest C2PA (asercja ``c2pa.actions``) własnym certyfikatem — czeka na
decyzję D20 i opinię prawną: testowy certyfikat ``c2patool`` nie jest uznawany.

Oba programy działają w piaskownicy wyniku (``agent.piaskownica``), tak jak program, który
plik zapisał: plik pochodzi od programu sterowanego przez model, a parser metadanych nie
powinien go czytać poza piaskownicą. Awaria oznaczania nie gubi wyniku — zostaje wpis
w dzienniku, a plik wraca bez znacznika.
"""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Callable
from pathlib import Path

from nexus.sciezki_programow import sciezka_programu

logger = logging.getLogger(__name__)

#: Kod IPTC dla treści utworzonej modelem uczonym na danych (słownik NewsCodes digitalsourcetype).
DIGITAL_SOURCE_TYPE = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
#: Komentarz w plikach dźwiękowych — pole, które pokazują odtwarzacze i edytory.
KOMENTARZ = f"Treść wygenerowana przez AI (IPTC DigitalSourceType: {DIGITAL_SOURCE_TYPE})"
EXIFTOOL = "/usr/bin/exiftool"
#: Rozszerzenia, do których ``exiftool`` zapisuje XMP (``exiftool -listwf``, wersja 13).
TYPY_EXIFTOOL = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".gif", ".avif", ".heic", ".heif", ".jxl",
     ".mp4", ".mov", ".m4v", ".m4a"}
)  # fmt: skip
#: Dźwięk bez zapisu XMP w ``exiftool`` — metadane kontenera przez ``ffmpeg -c copy``.
TYPY_DZWIEKU = frozenset({".wav", ".mp3", ".flac", ".ogg", ".opus"})

#: Programy tworzące obraz, wideo albo dźwięk modelem: w poleceniu, argumentach i skryptach
#: (jak kolejka ciężkich modeli w ``tools.programy``). Przedrostki nazw poleceń.
GENERATYWNE = (
    # Obraz i wideo z modelu na serwerze.
    "sd-cpp",
    "diffusers-cli",
    "comfyui",
    # Muzyka, efekty dźwiękowe, mowa i głos.
    "acestep-",
    "audiocpp-",
    "moss_tts",
    "wav2lip",
)
#: Programy generatywne rozpoznawane jako całe słowo: klienci API modeli obrazu, wideo i mowy
#: oraz lokalna synteza mowy.
GENERATYWNE_CALE_NAZWY = (
    "bfl",
    "fal",
    "replicate",
    "ideogram",
    "recraft",
    "openai-obraz",
    "gemini-obraz",
    "firefly",
    "elevenlabs",
    "wideo-api",
    "piper",
)
#: Środowiska Pythona z modelami generatywnymi: nazwy z indeksu (``python (lektor-xtts)``)
#: i katalogi środowisk w układzie według dziedzin.
SRODOWISKA_GENERATYWNE = ("lektor-", "muzyka-", "stable-audio", "awatar-", "glos-konwersja")
KATALOGI_GENERATYWNE = ("dzwiek/lektor/", "dzwiek/muzyka/", "dzwiek/konwersja-glosu/", "wideo/awatary/")
_WZOR_GENERATYWNYCH = re.compile(
    r"(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(nazwa) for nazwa in GENERATYWNE)
    + r")|(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(nazwa) for nazwa in GENERATYWNE_CALE_NAZWY)
    + r")(?![\w.-])|(?:/srodowiska/|python \()(?:"
    + "|".join(re.escape(nazwa) for nazwa in SRODOWISKA_GENERATYWNE)
    + r")|/danaco/programy/(?:"
    + "|".join(re.escape(katalog) for katalog in KATALOGI_GENERATYWNE)
    + r")"
)

#: Uruchomienie polecenia w piaskownicy wyniku: lista argumentów → kod wyjścia.
Uruchom = Callable[[list[str]], int]


def generatywny(polecenie: str, *teksty: str) -> bool:
    """Czy wywołanie uruchamia program generatywny (polecenie, argumenty albo treść skryptu)."""
    return any(_WZOR_GENERATYWNYCH.search(tekst) for tekst in (polecenie, *teksty))


def _ffmpeg() -> str:
    return str(sciezka_programu("ffmpeg", "ffmpeg"))


def polecenie_exiftool(pliki: list[str]) -> list[str]:
    """``exiftool`` dopisujący ``DigitalSourceType`` do XMP plików (ścieżki względne)."""
    return [
        EXIFTOOL,
        "-q",
        "-q",
        "-m",
        "-overwrite_original",
        f"-XMP-iptcExt:DigitalSourceType={DIGITAL_SOURCE_TYPE}",
        "--",
        *pliki,
    ]


def polecenie_ffmpeg(plik: str, cel: str) -> list[str]:
    """``ffmpeg`` kopiujący strumienie pliku dźwiękowego z dopisanym znacznikiem pochodzenia."""
    return [
        _ffmpeg(),
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-i",
        plik,
        "-map",
        "0",
        "-c",
        "copy",
        "-map_metadata",
        "0",
        "-metadata",
        f"comment={KOMENTARZ}",
        "-metadata",
        f"DigitalSourceType={DIGITAL_SOURCE_TYPE}",
        cel,
    ]


def oznacz(pliki: list[Path], katalog: Path, uruchom: Uruchom) -> list[Path]:
    """Dopisuje znacznik pochodzenia do wyników w ``katalog``; zwraca pliki oznaczone.

    ``uruchom`` wykonuje polecenie w piaskownicy z katalogiem roboczym ``katalog`` (zapis
    tylko tam). Błąd któregokolwiek kroku trafia do dziennika i nie przerywa pozostałych.
    """
    oznaczone: list[Path] = []
    obrazy = [plik for plik in pliki if plik.suffix.lower() in TYPY_EXIFTOOL]
    if obrazy:
        try:
            kod = uruchom(polecenie_exiftool([str(plik.relative_to(katalog)) for plik in obrazy]))
        except Exception as blad:  # noqa: BLE001 - wynik wraca bez znacznika, nie znika
            logger.warning("Oznaczanie treści AI (exiftool) nie powiodło się: %s", blad)
        else:
            if kod == 0:
                oznaczone.extend(obrazy)
            else:
                logger.warning("Oznaczanie treści AI: exiftool zakończył się kodem %s.", kod)
    for plik in (plik for plik in pliki if plik.suffix.lower() in TYPY_DZWIEKU):
        # Nazwa ukryta: gdyby plik tymczasowy został, nie wróci jako wynik programu.
        tymczasowy = plik.with_name(f".oznaczanie-{plik.name}")
        try:
            kod = uruchom(
                polecenie_ffmpeg(str(plik.relative_to(katalog)), str(tymczasowy.relative_to(katalog)))
            )
            if kod == 0 and tymczasowy.is_file() and tymczasowy.stat().st_size > 0:
                os.replace(tymczasowy, plik)
                oznaczone.append(plik)
            else:
                logger.warning("Oznaczanie treści AI: ffmpeg nie zapisał %s (kod %s).", plik.name, kod)
        except Exception as blad:  # noqa: BLE001 - wynik wraca bez znacznika, nie znika
            logger.warning("Oznaczanie treści AI (ffmpeg, %s) nie powiodło się: %s", plik.name, blad)
        finally:
            tymczasowy.unlink(missing_ok=True)
    return oznaczone
