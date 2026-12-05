# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/ffmpeg/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from nexus_media.ffmpeg import (
    MediaFile,
    MontageOptions,
    TransitionCatalog,
    load_custom_transitions,
)

FONT_FILE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# Opcjonalny plik własnych przejść (TSV); gdy zmienna nie jest ustawiona, działa katalog wbudowany.
TRANSITIONS_FILE = Path(os.environ.get("DANACO_NEXUS_2_TEST_TRANSITIONS_FILE", "transitions.tsv"))

requires_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or not Path(FONT_FILE).exists(),
    reason="Test wymaga ffmpeg i kroju DejaVu Sans Bold.",
)


def run_tool(arguments: list[str]) -> str:
    result = subprocess.run(arguments, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout + result.stderr


def probe(path: Path) -> dict[str, Any]:
    output = run_tool(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
    )
    result: dict[str, Any] = json.loads(output)
    return result


@pytest.fixture(scope="session")
def assets(tmp_path_factory: pytest.TempPathFactory) -> dict[str, MediaFile]:
    """Funkcja generuje ffmpegiem cztery zdjęcia, dwa klipy krótsze od ujęcia, lektora i podkład."""
    directory = tmp_path_factory.mktemp("assets")
    files: dict[str, MediaFile] = {}
    colors = ["red", "green", "blue", "yellow"]
    for index, color in enumerate(colors, start=1):
        path = directory / f"photo-{index}.png"
        run_tool(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"color=c={color}:s=800x600:d=1,drawbox=x=100:y=100:w=200:h=200:c=white:t=fill",
             "-frames:v", "1", str(path)]
        )  # fmt: skip
        files[f"photo-{index}"] = MediaFile(str(path), "image")
    for index in (1, 2):
        path = directory / f"clip-{index}.mp4"
        run_tool(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             "testsrc2=s=640x360:r=25:d=1.5", "-pix_fmt", "yuv420p", str(path)]
        )  # fmt: skip
        files[f"clip-{index}"] = MediaFile(str(path), "video", duration_s=1.5)
    voice = directory / "voice.wav"
    run_tool(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "sine=frequency=220:sample_rate=22050:duration=2", "-ac", "1", str(voice)]
    )  # fmt: skip
    files["voice-1"] = MediaFile(str(voice), "audio", duration_s=2.0)
    music = directory / "music.ogg"
    run_tool(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "sine=frequency=440:sample_rate=44100:duration=4", "-ac", "2", str(music)]
    )  # fmt: skip
    files["music"] = MediaFile(str(music), "audio", duration_s=4.0)
    return files


@pytest.fixture
def catalog() -> TransitionCatalog:
    custom = load_custom_transitions(TRANSITIONS_FILE) if TRANSITIONS_FILE.exists() else {}
    return TransitionCatalog(custom)


@pytest.fixture
def options(catalog: TransitionCatalog) -> MontageOptions:
    return MontageOptions(font_file=FONT_FILE, transitions=catalog)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
