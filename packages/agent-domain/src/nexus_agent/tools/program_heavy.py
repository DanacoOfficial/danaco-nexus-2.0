# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_heavy.py
# Responsibility:   Implements program_heavy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kolejka ciężkich modeli: rozpoznawanie programów, które liczą dużymi modelami."""

from __future__ import annotations

import re

#: Programy liczące ciężkimi modelami przechodzą przez kolejkę jednego modelu naraz. Wzorzec
#: rozpoznaje je w poleceniu, argumentach i skryptach z ``text_files`` — ciężki model wołany ze
#: skryptu bash
#: też zajmuje pamięć serwera.
HEAVY = (
    "sd-cpp",
    "audiocpp-",
    "acestep-",
    "sam3",
    "docling",
    "whisperx",
    "demucs",
    "blender",
    "colmap",
    "DensifyPointCloud",
    "llama-",
    "diffusers-cli",
    "realesrgan",
    "danaco-twarze",
    # Modele językowe i wizyjne za nakładkami (llama.cpp, CTranslate2): kilka GB i 16 wątków,
    # więc już dwa naraz zajmują cały procesor serwera.
    "ocr-vlm",
    "bielik",
    "pllum",
    "moondream",
    "madlad",
    # Programy bez własnego polecenia: środowisko Pythona albo skrypt w katalogu programu
    # (serwer nie ma uruchamiaczy python-*, moss-tts, comfyui, rife, rvm ani wav2lip).
    "comfyui",
    "moss_tts",
    "practical-rife",
    "robustvideomatting",
    "wav2lip",
)


#: Stała wymienia środowiska Pythona z ciężkimi modelami: nazwy z katalogu (``python
#: (lektor-chatterbox)``) i ze
#: starego
#: układu (``<katalog programów serwera>/srodowiska/<nazwa>/bin/python``).
HEAVY_ENVIRONMENTS = (
    "awatar-", "lektor-", "glos", "ocena", "3d", "obrazy", "stable-audio", "twarze", "wideo",
)  # fmt: skip


#: Stała wymienia te same środowiska w układzie według dziedzin: katalog środowiska leży pod
#: katalogiem programów serwera.
HEAVY_DIRS = (
    "wideo/awatary/", "dzwiek/lektor/", "dzwiek/muzyka/", "dzwiek/konwersja-glosu/", "obraz/ocena/",
    "3d/python-3d/", "obraz/python-obrazy/", "obraz/twarze/", "wideo/python-wideo/",
)  # fmt: skip


#: Ciężkie programy rozpoznawane jako całe słowo, nie przedrostek (``CIEZKIE``): ``pbrt``
#: renderuje na wszystkich rdzeniach, a ``pbrt-imgtool`` tylko przelicza obraz; plik
#: ``florence2_opis.py`` w argumentach nie jest wywołaniem modelu.
HEAVY_WHOLE_NAMES = (
    # Stała wymienia modele obrazu, OCR i mowy za nakładkami: florence2 około 5 GB, PaddleOCR (także
    # pp_structurev3) kilka GB na 16 wątkach, pycaps z transkrypcją whisper turbo.
    "florence2",
    "easyocr",
    "paddleocr",
    "python-paddleocr",
    "pycaps",
    # Stała wymienia render i kompozycję na wszystkich rdzeniach oraz SonarQube (JVM około 2,9 GB).
    "pbrt",
    "python-bpy",
    "NatronRenderer",
    "sonarqube",
)


_HEAVY_PATTERN = re.compile(
    r"(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in HEAVY)
    + r")|(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in HEAVY_WHOLE_NAMES)
    + r")(?![\w.-])|(?:/srodowiska/|python \()(?:"
    + "|".join(re.escape(name) for name in HEAVY_ENVIRONMENTS)
    + r")|/danaco-nexus/danaco-programs/(?:"
    + "|".join(re.escape(directory) for directory in HEAVY_DIRS)
    + r")"
)


def _heavy(command: str, *texts: str) -> bool:
    return any(_HEAVY_PATTERN.search(text) for text in (command, *texts))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
