# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/selection.py
# Responsibility:   Implements selection.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Prośba do człowieka o zaznaczenie obiektu na zdjęciu albo filmie (``ask_user_selection``).

To nie gotowiec: narzędzie niczego nie wycina. Pokazuje w oknie rozmowy obraz albo pierwszą
klatkę filmu, czeka, aż człowiek kliknie obiekt (i obszary do pominięcia) albo narysuje
ramkę, i oddaje agentowi współrzędne w pikselach oryginału. Maskę liczy potem sam agent
programem ``sam3`` przez ``run_program``.
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from typing import Any

from PIL import Image
from pydantic import Field

from nexus_agent.engine import selections
from nexus_agent.programs.paths import program_path
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)
from nexus_agent.tools.common import file_kind
from nexus_agent.tools.programs import _input_name

#: Formaty, które pokaże przeglądarka i które przyjmuje sam3.
IMAGES = {".jpg", ".jpeg", ".png"}
VIDEOS = {".mp4", ".webm", ".mov", ".m4v"}
MODEL_SAM3 = "/danaco-nexus/danaco-programs/modele/wideo/sam3/edgetam_f16.ggml"
SAM3_THREADS = 8


class SelectionInput(ToolInput):
    file_id: str = Field(description="Zdjęcie (JPG, PNG) albo film (MP4, WEBM, MOV) z rozmowy.")
    question: str = Field(
        "Kliknij, co wyciąć. Prawy przycisk albo „Pomiń” oznacza obszar do pominięcia; możesz też "
        "narysować ramkę.",
        max_length=300,
        description="Krótka prośba widoczna nad obrazem, np. „Kliknij osobę, którą zostawiamy”.",
    )
    limit_s: int = Field(
        selections.DEFAULT_TIME_S, ge=30, le=1800, description="Jak długo czekać na kliknięcia."
    )


def _video_dimensions(path: str) -> tuple[int, int]:
    program = shutil.which("ffprobe") or str(program_path("ffmpeg", "ffprobe"))
    result = subprocess.run(
        [
            program,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            path,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    try:
        stream = json.loads(result.stdout)["streams"][0]
        return int(stream["width"]), int(stream["height"])
    except (ValueError, KeyError, IndexError) as error:
        raise ToolError("Nie udało się odczytać wymiarów filmu.") from error


def _sam3_command(name: str, video: bool, data: dict) -> str:
    # Ta sama nazwa, pod którą run_program kładzie plik w katalogu roboczym.
    input_ = shlex.quote(_input_name(name))
    parts = ["sam3", "--model", MODEL_SAM3, "--video" if video else "--image", input_]
    parts += [f"--point {x},{y}" for x, y in data.get("punkty") or []]
    parts += [f"--neg {x},{y}" for x, y in data.get("pominiete") or []]
    if data.get("ramka"):
        parts.append("--box " + ",".join(str(v) for v in data["ramka"]))
    parts += [
        "--out",
        "maska",
        "--overlay",
        "podglad.mp4" if video else "podglad.png",
        "--threads",
        str(SAM3_THREADS),
    ]
    if video:
        parts += ["--frames", "12"]
    return " ".join(parts)


def _image_size(file: Any, video: bool) -> tuple[int, int]:
    """Funkcja zwraca wymiary obrazu albo pierwszej klatki filmu w pikselach."""
    if video:
        return _video_dimensions(str(file.path))
    with Image.open(file.path) as image:
        return image.size


def _selection_result(
    file: Any, width: int, height: int, video: bool, data: dict[str, Any]
) -> ToolResult:
    """Funkcja zwraca współrzędne zaznaczenia i gotowe polecenie ``sam3`` dla ``run_program``."""
    result = {
        "plik": file.name,
        "szerokosc": width,
        "wysokosc": height,
        "punkty": data.get("punkty") or [],
        "pominiete": data.get("pominiete") or [],
        "ramka": data.get("ramka"),
        "sam3": _sam3_command(file.name, video, data),
        "dalej": "Uruchom sam3 przez run_program (give_back: podgląd i maska), pokaż użytkownikowi "
        "nakładkę i zakończ odpowiedź pytaniem, czy maska pasuje. Obrazu nie zmieniaj przed "
        "potwierdzeniem.",
    }
    description = (
        f"Zaznaczenie: punkty {len(result['punkty'])}, pominięte {len(result['pominiete'])}"
        + (", ramka" if result["ramka"] else "")
    )
    return ToolResult(result, description)


@registry.register(
    "ask_user_selection",
    """Prosi użytkownika o zaznaczenie obiektu myszką na zdjęciu albo pierwszej klatce filmu:
kliknięcia w obiekt, obszary do pominięcia i ramka. Czeka na odpowiedź i oddaje współrzędne
w pikselach oryginału oraz gotowe polecenie sam3 do run_program. Używaj zawsze, gdy trzeba
wskazać, co wyciąć, rozmyć, przebarwić albo zostawić — nie zgaduj obiektu sam. Po masce
pokaż podgląd i zapytaj, czy pasuje; poprawki to kolejne wywołanie na podglądzie.""",
    SelectionInput,
)
def ask_user_selection(ctx: ToolContext, args: SelectionInput) -> ToolResult:
    file = ctx.file(args.file_id)
    extension = file.path.suffix.lower()
    video = extension in VIDEOS or file_kind(file) == "video"
    if video and extension not in VIDEOS:
        raise ToolError("Ten film trzeba najpierw zapisać jako MP4 (ffmpeg przez run_program).")
    if not video and extension not in IMAGES:
        raise ToolError(
            "Zaznaczać da się na JPG i PNG — zamień zdjęcie na PNG (magick przez run_program) "
            "i podaj file_id wyniku."
        )
    width, height = _image_size(file, video)
    request = selections.create(
        ctx.settings.data_dir,
        owner=str(ctx.owner_id),
        run_id=str(ctx.run_id),
        file_id=str(file.id),
        width=width,
        height=height,
        kind="film" if video else "zdjecie",
    )
    shown = ctx.report(
        "zaznaczenie",
        {
            "id": request["id"],
            "plik": {"id": str(file.id), "name": file.name, "mime": file.mime, "size": file.size},
            "szerokosc": width,
            "wysokosc": height,
            "rodzaj": request["rodzaj"],
            "pytanie": args.question,
        },
    )
    if not shown:
        raise ToolError("Zaznaczanie myszką działa tylko w oknie rozmowy.")
    ctx.progress("Czekam, aż zaznaczysz obiekt…")
    data = selections.wait(ctx.settings.data_dir, request["id"], ctx.cancel.is_set, args.limit_s)
    ctx.check_cancelled()
    if data is None:
        raise ToolError(
            f"Użytkownik nie zaznaczył obiektu w ciągu {args.limit_s} s. "
            "Zapytaj, czy chce wrócić do zaznaczania."
        )
    if data.get("anulowano"):
        return ToolResult({"anulowano": True}, "Użytkownik zrezygnował z zaznaczania.")
    return _selection_result(file, width, height, video, data)


__all__ = ["ask_user_selection"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
