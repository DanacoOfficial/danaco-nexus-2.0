"""Wyniki programów generatywnych oznaczone jako treść AI (IPTC ``DigitalSourceType``, etap 1 Z41)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from support.harness import ToolHarness

from nexus_agent.sandbox import provenance
from nexus_agent.sandbox import bwrap
from nexus_agent.programs.paths import sciezka_programu
from nexus_agent.tools.base import registry

wymaga_piaskownicy = pytest.mark.skipif(not bwrap.dostepna(), reason="Brak działającego bwrap")
FFMPEG = sciezka_programu("ffmpeg", "ffmpeg")
FFPROBE = sciezka_programu("ffmpeg", "ffprobe")
wymaga_programow = pytest.mark.skipif(
    not (Path(provenance.EXIFTOOL).is_file() and FFMPEG.is_file() and FFPROBE.is_file()),
    reason="Brak exiftool albo ffmpeg",
)
#: Atrapa programu generatywnego: nazwa programu w komentarzu skryptu, pliki z ffmpeg.
ATRAPA = f"""# atrapa programu generatywnego (sd-cpp): obraz, film i dźwięk
FF={FFMPEG}
$FF -v error -f lavfi -i color=c=red:s=16x16 -frames:v 1 obraz.png
$FF -v error -f lavfi -i color=c=blue:s=16x16:d=0.2 -pix_fmt yuv420p film.mp4
$FF -v error -f lavfi -i sine=d=0.2 ton.wav
$FF -v error -f lavfi -i sine=d=0.2 ton.mp3
echo gotowe > opis.txt
"""


def wywolaj(harness: ToolHarness, nazwa: str, /, **argumenty: object):  # type: ignore[no-untyped-def]
    narzedzie = registry.get(nazwa)
    return narzedzie.handler(harness.context(), narzedzie.parse(argumenty))


def _xmp(plik: Path) -> str:
    wynik = subprocess.run(
        [provenance.EXIFTOOL, "-s3", "-XMP-iptcExt:DigitalSourceType", str(plik)],
        capture_output=True,
        text=True,
        check=True,
    )
    return wynik.stdout.strip()


def _znaczniki_dzwieku(plik: Path) -> dict[str, str]:
    wynik = subprocess.run(
        [str(FFPROBE), "-v", "error", "-show_entries", "format_tags", "-of", "json", str(plik)],
        capture_output=True,
        text=True,
        check=True,
    )
    tagi = json.loads(wynik.stdout).get("format", {}).get("tags", {})
    return {nazwa.lower(): wartosc for nazwa, wartosc in tagi.items()}


def test_rozpoznaje_programy_generatywne() -> None:
    generatywny = provenance.generatywny
    assert generatywny("sd-cpp") and generatywny("/danaco/programy/bin/acestep-ace-synth")
    assert generatywny("bash", "gen.sh", "acestep-ace-lm --models m --request podklad.json")
    assert generatywny("python (lektor-chatterbox)") and generatywny("python (stable-audio)")
    assert generatywny("/danaco/programy/dzwiek/lektor/f5/srodowisko/bin/python")
    assert generatywny("/danaco/programy/dzwiek/muzyka/acestep-cpp/program/src/build/ace-synth")
    assert generatywny("piper", "--model", "pl.onnx")
    assert generatywny("bash", "run.sh", "cd /danaco/programy/comfyui && .venv/bin/python main.py --cpu")
    # Bez fałszywych trafień: obróbka bez modelu, słowa zawierające nazwę programu.
    assert not generatywny("magick", "a.png", "b.jpg") and not generatywny("bash", "echo false > wynik.txt")
    assert not generatywny("python (dzwiek)", "glosnosc.py")
    assert not generatywny("ffmpeg", "-i", "piperka.wav")


@wymaga_piaskownicy
@wymaga_programow
def test_wynik_programu_generatywnego_oznaczony_jako_tresc_ai(harness: ToolHarness) -> None:
    """PNG, MP4, WAV i MP3 z programu generatywnego niosą znacznik IPTC trainedAlgorithmicMedia."""
    wynik = wywolaj(
        harness, "run_program", polecenie="bash", argumenty=["gen.sh"], pliki_tekstowe={"gen.sh": ATRAPA}
    )

    pliki = {plik.name: plik.path for plik in wynik.files}
    assert sorted(wynik.data["oznaczone_jako_ai"]) == ["film.mp4", "obraz.png", "ton.mp3", "ton.wav"]
    assert _xmp(pliki["obraz.png"]) == provenance.DIGITAL_SOURCE_TYPE
    assert _xmp(pliki["film.mp4"]) == provenance.DIGITAL_SOURCE_TYPE
    mp3 = _znaczniki_dzwieku(pliki["ton.mp3"])
    assert mp3["digitalsourcetype"] == provenance.DIGITAL_SOURCE_TYPE
    assert provenance.DIGITAL_SOURCE_TYPE in _znaczniki_dzwieku(pliki["ton.wav"])["comment"]
    # Pliki bez obsługi metadanych wracają bez zmian, a plików tymczasowych nie ma.
    assert pliki["opis.txt"].read_text(encoding="utf-8") == "gotowe\n"
    assert not any(nazwa.startswith(".oznaczanie-") for nazwa in pliki)


@wymaga_piaskownicy
@wymaga_programow
def test_zwykly_program_bez_znacznika(harness: ToolHarness) -> None:
    skrypt = f"{FFMPEG} -v error -f lavfi -i color=c=red:s=16x16 -frames:v 1 obraz.png"
    wynik = wywolaj(harness, "run_program", polecenie="bash", argumenty=["-c", skrypt])

    (plik,) = wynik.files
    assert "oznaczone_jako_ai" not in wynik.data
    assert _xmp(plik.path) == ""


def test_awaria_oznaczania_nie_gubi_wyniku(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Błąd exiftool albo ffmpeg zostawia plik bez znacznika i wpis w dzienniku — wynik zostaje."""
    obraz, dzwiek = tmp_path / "obraz.png", tmp_path / "ton.wav"
    obraz.write_bytes(b"png")
    dzwiek.write_bytes(b"wav")

    def awaria(argumenty: list[str]) -> int:
        raise RuntimeError("piaskownica nie ruszyła")

    assert provenance.oznacz([obraz, dzwiek], tmp_path, awaria) == []
    assert obraz.read_bytes() == b"png" and dzwiek.read_bytes() == b"wav"
    assert "Oznaczanie treści AI" in caplog.text
    assert provenance.oznacz([obraz, dzwiek], tmp_path, lambda _argumenty: 1) == []
    assert sorted(plik.name for plik in tmp_path.iterdir()) == ["obraz.png", "ton.wav"]
