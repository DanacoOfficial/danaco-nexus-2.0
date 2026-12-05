# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/provenance.py
# Responsibility:   Implements provenance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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
decyzję właściciela i opinię prawną: testowy certyfikat ``c2patool`` nie jest uznawany.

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

from nexus_agent.programs.paths import program_path

logger = logging.getLogger(__name__)

#: Stała zawiera kod IPTC dla treści utworzonej modelem uczonym na danych (słownik NewsCodes
#: digitalsourcetype).
DIGITAL_SOURCE_TYPE = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
#: Komentarz w plikach dźwiękowych — pole, które pokazują odtwarzacze i edytory.
COMMENT = f"Treść wygenerowana przez AI (IPTC DigitalSourceType: {DIGITAL_SOURCE_TYPE})"
EXIFTOOL = "/usr/bin/exiftool"
#: Rozszerzenia, do których ``exiftool`` zapisuje XMP (``exiftool -listwf``, wersja 13).
EXIFTOOL_TYPES = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".gif", ".avif", ".heic", ".heif", ".jxl",
     ".mp4", ".mov", ".m4v", ".m4a"}
)  # fmt: skip
#: Dźwięk bez zapisu XMP w ``exiftool`` dostaje metadane kontenera przez ``ffmpeg -c copy``.
SOUND_TYPES = frozenset({".wav", ".mp3", ".flac", ".ogg", ".opus"})

#: Stała wykrywa programy tworzące obraz, wideo albo dźwięk modelem: w poleceniu, argumentach i
#: skryptach
#: (jak kolejka ciężkich modeli w ``tools.programy``). Pole zawiera przedrostki nazw poleceń.
GENERATIVE = (
    # Stała wymienia programy tworzące obraz i wideo z modelu na serwerze.
    "sd-cpp",
    "diffusers-cli",
    "comfyui",
    # Stała wymienia programy tworzące muzykę, efekty dźwiękowe, mowę i głos.
    "acestep-",
    "audiocpp-",
    "moss_tts",
    "wav2lip",
)
#: Stała wymienia programy generatywne rozpoznawane jako całe słowo: lokalna synteza mowy. Klientów
#: płatnych
#: API modeli obrazu, wideo i mowy katalog serwera nie ma.
GENERATIVE_WHOLE_NAMES = ("piper",)
#: Stała wymienia środowiska Pythona z modelami generatywnymi: nazwy z indeksu (``python
#: (lektor-chatterbox)``)
#: i katalogi środowisk w układzie według dziedzin.
GENERATIVE_ENVIRONMENT = ("lektor-", "stable-audio", "awatar-", "glos-konwersja")
GENERATIVE_DIRECTORIES = (
    "dzwiek/lektor/",
    "dzwiek/muzyka/",
    "dzwiek/konwersja-glosu/",
    "wideo/awatary/",
)
_GENERATIVE_PATTERN = re.compile(
    r"(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in GENERATIVE)
    + r")|(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in GENERATIVE_WHOLE_NAMES)
    + r")(?![\w.-])|(?:/srodowiska/|python \()(?:"
    + "|".join(re.escape(name) for name in GENERATIVE_ENVIRONMENT)
    + r")|/danaco-nexus/danaco-programs/(?:"
    + "|".join(re.escape(directory) for directory in GENERATIVE_DIRECTORIES)
    + r")"
)

#: Typ opisuje uruchomienie polecenia w piaskownicy wyniku: lista argumentów — kod wyjścia.
Start = Callable[[list[str]], int]


def generative(command: str, *texts: str) -> bool:
    """Czy wywołanie uruchamia program generatywny (polecenie, argumenty albo treść skryptu)."""
    return any(_GENERATIVE_PATTERN.search(text) for text in (command, *texts))


def _ffmpeg() -> str:
    return str(program_path("ffmpeg", "ffmpeg"))


def exiftool_command(files: list[str]) -> list[str]:
    """Funkcja buduje wywołanie ``exiftool``, które dopisuje ``DigitalSourceType`` do XMP plików
    (ścieżki względne)."""
    return [
        EXIFTOOL,
        "-q",
        "-q",
        "-m",
        "-overwrite_original",
        f"-XMP-iptcExt:DigitalSourceType={DIGITAL_SOURCE_TYPE}",
        "--",
        *files,
    ]


def ffmpeg_command(file: str, target: str) -> list[str]:
    """Funkcja buduje wywołanie ``ffmpeg``, które kopiuje strumienie pliku dźwiękowego z dopisanym
    znacznikiem pochodzenia."""
    return [
        _ffmpeg(),
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-i",
        file,
        "-map",
        "0",
        "-c",
        "copy",
        "-map_metadata",
        "0",
        "-metadata",
        f"comment={COMMENT}",
        "-metadata",
        f"DigitalSourceType={DIGITAL_SOURCE_TYPE}",
        target,
    ]


def mark(files: list[Path], directory: Path, start: Start) -> list[Path]:
    """Dopisuje znacznik pochodzenia do wyników w ``katalog``; zwraca pliki oznaczone.

    ``uruchom`` wykonuje polecenie w piaskownicy z katalogiem roboczym ``katalog`` (zapis
    tylko tam). Błąd któregokolwiek kroku trafia do dziennika i nie przerywa pozostałych.
    """
    marked: list[Path] = []
    images = [file for file in files if file.suffix.lower() in EXIFTOOL_TYPES]
    if images:
        try:
            code = start(exiftool_command([str(file.relative_to(directory)) for file in images]))
        except Exception as error:  # noqa: BLE001 - wynik wraca bez znacznika, nie znika
            logger.warning("Oznaczanie treści AI (exiftool) nie powiodło się: %s", error)
        else:
            if code == 0:
                marked.extend(images)
            else:
                logger.warning("Oznaczanie treści AI: exiftool zakończył się kodem %s.", code)
    for file in (file for file in files if file.suffix.lower() in SOUND_TYPES):
        # Nazwa ukryta: gdyby plik tymczasowy został, nie wróci jako wynik programu.
        temporary = file.with_name(f".oznaczanie-{file.name}")
        try:
            code = start(
                ffmpeg_command(
                    str(file.relative_to(directory)), str(temporary.relative_to(directory))
                )
            )
            if code == 0 and temporary.is_file() and temporary.stat().st_size > 0:
                os.replace(temporary, file)
                marked.append(file)
            else:
                logger.warning(
                    "Oznaczanie treści AI: ffmpeg nie zapisał %s (kod %s).", file.name, code
                )
        except Exception as error:  # noqa: BLE001 - wynik wraca bez znacznika, nie znika
            logger.warning(
                "Oznaczanie treści AI (ffmpeg, %s) nie powiodło się: %s", file.name, error
            )
        finally:
            temporary.unlink(missing_ok=True)
    return marked

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
