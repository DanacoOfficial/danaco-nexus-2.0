# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_provenance.py
# Responsibility:   Implements test_provenance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wyniki programów generatywnych oznaczone jako treść AI (IPTC ``DigitalSourceType``,
etap 1)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from nexus_agent.programs.paths import program_path
from nexus_agent.sandbox import bwrap_runtime, provenance
from nexus_agent.tools.base import registry

from support.harness import ToolHarness

requires_sandbox = pytest.mark.skipif(
    not bwrap_runtime.available(), reason="Brak działającego bwrap"
)
FFMPEG = program_path("ffmpeg", "ffmpeg")
FFPROBE = program_path("ffmpeg", "ffprobe")
requires_program = pytest.mark.skipif(
    not (Path(provenance.EXIFTOOL).is_file() and FFMPEG.is_file() and FFPROBE.is_file()),
    reason="Brak exiftool albo ffmpeg",
)
#: Stała zawiera atrapę programu generatywnego: nazwa programu leży w komentarzu skryptu, pliki
#: pochodzą z ffmpeg.
STUB = f"""# atrapa programu generatywnego (sd-cpp): obraz, film i dźwięk
FF={FFMPEG}
$FF -v error -f lavfi -i color=c=red:s=16x16 -frames:v 1 obraz.png
$FF -v error -f lavfi -i color=c=blue:s=16x16:d=0.2 -pix_fmt yuv420p film.mp4
$FF -v error -f lavfi -i sine=d=0.2 ton.wav
$FF -v error -f lavfi -i sine=d=0.2 ton.mp3
echo gotowe > opis.txt
"""


def call(harness: ToolHarness, name: str, /, **arguments: object):  # type: ignore[no-untyped-def]
    tool = registry.get(name)
    return tool.handler(harness.context(), tool.parse(arguments))


def _xmp(file: Path) -> str:
    result = subprocess.run(
        [provenance.EXIFTOOL, "-s3", "-XMP-iptcExt:DigitalSourceType", str(file)],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _sound_markers(file: Path) -> dict[str, str]:
    result = subprocess.run(
        [str(FFPROBE), "-v", "error", "-show_entries", "format_tags", "-of", "json", str(file)],
        capture_output=True,
        text=True,
        check=True,
    )
    tagi = json.loads(result.stdout).get("format", {}).get("tags", {})
    return {name.lower(): value for name, value in tagi.items()}


def test_recognizes_generative_programs() -> None:
    generative = provenance.generative
    assert generative("sd-cpp") and generative("/danaco-nexus/danaco-programs/bin/acestep-ace-synth")
    assert generative("bash", "gen.sh", "acestep-ace-lm --models m --request podklad.json")
    assert generative("python (lektor-chatterbox)") and generative("python (stable-audio)")
    assert generative("/danaco-nexus/danaco-programs/dzwiek/lektor/f5/srodowisko/bin/python")
    assert generative("/danaco-nexus/danaco-programs/dzwiek/muzyka/acestep-cpp/program/src/build/ace-synth")
    assert generative("piper", "--model", "pl.onnx")
    assert generative(
        "bash", "run.sh", "cd /danaco-nexus/danaco-programs/comfyui && .venv/bin/python main.py --cpu"
    )
    # Bez fałszywych trafień: obróbka bez modelu, słowa zawierające nazwę programu.
    assert not generative("magick", "a.png", "b.jpg") and not generative(
        "bash", "echo false > wynik.txt"
    )
    assert not generative("python (dzwiek)", "glosnosc.py")
    assert not generative("ffmpeg", "-i", "piperka.wav")


@requires_sandbox
@requires_program
def test_generative_program_result_marked_as_ai_content(harness: ToolHarness) -> None:
    """PNG, MP4, WAV i MP3 z programu generatywnego niosą znacznik IPTC trainedAlgorithmicMedia."""
    result = call(
        harness, "run_program", command="bash", arguments=["gen.sh"], text_files={"gen.sh": STUB}
    )

    files = {file.name: file.path for file in result.files}
    assert sorted(result.data["oznaczone_jako_ai"]) == [
        "film.mp4",
        "obraz.png",
        "ton.mp3",
        "ton.wav",
    ]
    assert _xmp(files["obraz.png"]) == provenance.DIGITAL_SOURCE_TYPE
    assert _xmp(files["film.mp4"]) == provenance.DIGITAL_SOURCE_TYPE
    mp3 = _sound_markers(files["ton.mp3"])
    assert mp3["digitalsourcetype"] == provenance.DIGITAL_SOURCE_TYPE
    assert provenance.DIGITAL_SOURCE_TYPE in _sound_markers(files["ton.wav"])["comment"]
    # Pliki bez obsługi metadanych wracają bez zmian, a plików tymczasowych nie ma.
    assert files["opis.txt"].read_text(encoding="utf-8") == "gotowe\n"
    assert not any(name.startswith(".oznaczanie-") for name in files)


@requires_sandbox
@requires_program
def test_plain_program_without_marker(harness: ToolHarness) -> None:
    script = f"{FFMPEG} -v error -f lavfi -i color=c=red:s=16x16 -frames:v 1 obraz.png"
    result = call(harness, "run_program", command="bash", arguments=["-c", script])

    (file,) = result.files
    assert "oznaczone_jako_ai" not in result.data
    assert _xmp(file.path) == ""


def test_marking_failure_keeps_result(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Błąd exiftool albo ffmpeg zostawia plik bez znacznika i wpis w dzienniku — wynik zostaje."""
    image, sound = tmp_path / "obraz.png", tmp_path / "ton.wav"
    image.write_bytes(b"png")
    sound.write_bytes(b"wav")

    def failure(arguments: list[str]) -> int:
        raise RuntimeError("piaskownica nie ruszyła")

    assert provenance.mark([image, sound], tmp_path, failure) == []
    assert image.read_bytes() == b"png" and sound.read_bytes() == b"wav"
    assert "Oznaczanie treści AI" in caplog.text
    assert provenance.mark([image, sound], tmp_path, lambda _arguments: 1) == []
    assert sorted(file.name for file in tmp_path.iterdir()) == ["obraz.png", "ton.wav"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
