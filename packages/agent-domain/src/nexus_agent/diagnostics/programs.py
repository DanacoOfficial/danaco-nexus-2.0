# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/diagnostics/programs.py
# Responsibility:   Implements programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kontrole programów, z których korzystają narzędzia i agent."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.diagnostics.check import Check, run_program

REQUIRED_TESSERACT_LANGUAGES = ("pol", "eng", "osd")
PROGRAMS = ("soffice", "ffmpeg", "ffprobe", "magick", "unpaper", "inkscape")

#: Programy wywoływane przez narzędzia agenta; pusta, bo agent uruchamia programy przez
#: ``run_program``. Zgodności listy ze źródłami pilnuje test narzędzi.
TOOL_PROGRAMS: tuple[str, ...] = ()

#: Narzędzia agenta oparte na modelach o licencji niekomercyjnej i powód, dla którego nie wolno
#: sprzedawać dostępu do nich bez rozstrzygnięcia licencji.
NON_COMMERCIAL_TOOLS: dict[str, str] = {
    "run_program": "uruchamia każdy program serwera, także modele niekomercyjne: F5-TTS \
(CC-BY-NC), "
    "InsightFace, SDXL-Turbo, pyiqa (PolyForm-NC), FaceFusion i Wav2Lip",
}


def check_programs() -> list[Check]:
    """Funkcja sprawdza obecność programów narzędziowych i języków Tesseract."""
    checks = []
    tesseract = shutil.which("tesseract")
    if tesseract:
        languages = {
            line.strip()
            for line in run_program([tesseract, "--list-langs"]).stdout.splitlines()[1:]
        }
        missing = [lang for lang in REQUIRED_TESSERACT_LANGUAGES if lang not in languages]
        detail = f"języki: {', '.join(sorted(languages))}" + (
            f"; brak: {missing}" if missing else ""
        )
        checks.append(Check("tesseract", not missing, detail))
    else:
        checks.append(Check("tesseract", False, "brak programu"))
    for program in PROGRAMS:
        path = shutil.which(program)
        checks.append(Check(program, path is not None, path or "brak programu"))
    return checks


def check_tool_programs() -> Check:
    """Czy każdy program wywoływany przez narzędzia agenta jest na ścieżce usługi."""
    missing = [program for program in TOOL_PROGRAMS if shutil.which(program) is None]
    if not missing:
        return Check("programy narzędzi", True, f"{len(TOOL_PROGRAMS)} programów na ścieżce")
    return Check(
        "programy narzędzi", False, f"poza ścieżką: {', '.join(missing)} — sprawdź PATH usługi"
    )


def check_server_programs() -> Check:
    """Ile programów serwera agent ma w dziedzinach.

    Dziedziny powstają z katalogu serwera przy każdym zadaniu. Pusty katalog nie psuje rozmowy,
    ale agent nie wiedziałby wtedy o żadnym programie — stąd ostrzeżenie w treści.
    """
    from nexus_agent.programs.catalog import program_count

    count = program_count()
    if not count:
        return Check(
            "programy serwera", True, "katalog programów niedostępny — agent nie ma dziedzin"
        )
    return Check("programy serwera", True, f"{count} programów w dziedzinach agenta")


def check_realesrgan(settings: Settings) -> Check:
    """Real-ESRGAN: plik wykonywalny, modele i test na obrazie 16×16 (Vulkan na CPU)."""
    from PIL import Image

    from nexus_agent.tools.image_upscale import _lavapipe_icd

    root = settings.realesrgan_dir
    executable = root / "realesrgan-ncnn-vulkan"
    if not executable.is_file():
        return Check("real-esrgan", False, f"brak {executable}")
    with tempfile.TemporaryDirectory() as directory:
        source, target = Path(directory) / "a.png", Path(directory) / "b.png"
        Image.new("RGB", (16, 16), "white").save(source)
        completed = run_program(
            [str(executable), "-i", str(source), "-o", str(target)]
            + ["-n", "realesr-animevideov3-x2", "-s", "2", "-m", str(root / "models")],
            timeout=120,
            env={**os.environ, "VK_ICD_FILENAMES": _lavapipe_icd()},
        )
        ok = target.is_file()
    detail = (
        "działa (Vulkan: " + (_lavapipe_icd() or "domyślny") + ")"
        if ok
        else completed.stderr.strip()[-300:]
    )
    return Check("real-esrgan", ok, detail)


def check_font() -> Check:
    """Funkcja sprawdza czcionkę warstwy tekstowej PDF."""
    from nexus_agent.ocr.pdf_processor import PdfProcessingError, find_text_layer_font

    try:
        return Check("czcionka PDF", True, str(find_text_layer_font()))
    except PdfProcessingError as error:
        return Check("czcionka PDF", False, str(error))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
