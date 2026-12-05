# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_programs.py
# Responsibility:   Implements test_programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wszystkie programy serwera w rozmowie: spis (``server_programs``) i piaskownica
(``run_program``).

Każdy klient dostaje tu powłokę serwera, więc testy idą na prawdziwej piaskownicy i prawdziwych
programach. Najważniejsze są testy izolacji: kodu Nexusa, jego sekretów i sieci nie ma
w zasięgu, a dowiązanie do pliku serwera nie wraca jako wynik — wyniki zbiera proces roboczy
już poza piaskownicą, więc poszedłby za nim do prawdziwego pliku.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from nexus_agent.diagnostics.programs import NON_COMMERCIAL_TOOLS
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.programs.paths import program_path
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
)
from nexus_agent.tools import programs as program_tools
from nexus_agent.tools.base import ToolError, registry

from support.harness import ToolHarness
from support.programs import call, requires_sandbox
from support.scans import requires_program

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def registry_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Katalog serwera w miniaturze: programy z wywołaniem, bez niego i ukryte."""
    directory = tmp_path / "rejestr"
    directory.mkdir()
    program = tmp_path / "program"
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    program.chmod(0o755)
    entries = [
        {
            "polecenie": "lilypond",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Sklad nut do PDF z zapisu tekstowego.",
            "kiedy_uzywac": ["partytura"],
            "wywolanie": "lilypond -o nuty nuty.ly",
        },
        {
            "polecenie": "darktable-cli",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Wywolywanie zdjec RAW wsadowo.",
            "kiedy_uzywac": ["zdjecia RAW z aparatu"],
        },
        {
            "polecenie": "danaco-muzyka",
            "sciezka": str(program),
            "dzial": "grafika",
            "do_czego": "Utwor z opisu i tekstu.",
            "kiedy_uzywac": ["piosenka"],
        },
        {
            "polecenie": "claude",
            "sciezka": str(program),
            "dzial": "inne",
            "do_czego": "Silnik.",
            "kiedy_uzywac": ["nigdy"],
        },
    ]
    (directory / "media.json").write_text(
        json.dumps({"dzial": "media", "narzedzia": entries}), encoding="utf-8"
    )
    monkeypatch.setattr(program_catalog, "REGISTRY", directory)
    # Katalog w miniaturze zostaje miniaturą także tam, gdzie serwer ma instrukcje programów.
    monkeypatch.setattr(program_catalog, "SKILLS", tmp_path / "skille-brak")
    return directory


# --- spis -------------------------------------------------------------------------------------


def test_tools_are_in_registry_and_license_check() -> None:
    assert {"server_programs", "run_program"} <= set(registry.names())
    # Uruchamia też modele niekomercyjne — diagnostyka musi o tym mówić, gdy ruszy sprzedaż.
    assert "run_program" in NON_COMMERCIAL_TOOLS


def test_listing_searches_despite_inflection_and_diacritics(
    harness: ToolHarness, registry_dir: Path
) -> None:
    result = call(harness, "server_programs", search="nuty")
    assert result.data["programy"] == [
        {
            "program": "lilypond",
            "opis": "Sklad nut do PDF z zapisu tekstowego.",
            "dziedzina": "grafika",
        }
    ]
    raw = call(harness, "server_programs", search="zdjęcia RAW")
    assert raw.data["programy"][0]["program"] == "darktable-cli"


def test_listing_opens_area_and_gives_tree(harness: ToolHarness, registry_dir: Path) -> None:
    (registry_dir.parent / "dzialy.json").write_text(
        json.dumps({"grafika": "Grafika i nuty."}), encoding="utf-8"
    )
    tree = call(harness, "server_programs").data
    assert tree["dziedziny"] == {"grafika": {"opis": "Grafika i nuty.", "programow": 3}}
    area = call(harness, "server_programs", area="grafika").data
    assert [p["program"] for p in area["programy"]] == [
        "danaco-muzyka",
        "darktable-cli",
        "lilypond",
    ]
    assert area["opis"] == "Grafika i nuty."
    with pytest.raises(ToolError, match="Nie ma dziedziny „nie-ma”. Dziedziny: grafika"):
        call(harness, "server_programs", area="nie-ma")


def test_listing_does_not_show_agent_engine(harness: ToolHarness, registry_dir: Path) -> None:
    """Nazwa silnika nie wychodzi do użytkownika — także przez spis programów."""
    assert call(harness, "server_programs", search="claude").data["programy"] == []
    review = call(harness, "server_programs").data
    assert "claude" not in json.dumps(review)
    assert review["programow"] == 3
    assert "claude" not in json.dumps(call(harness, "server_programs", area="grafika").data)


# --- uruchomienie ------------------------------------------------------------------------------


@requires_sandbox
def test_denials_state_reason(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="niedostępny"):
        call(harness, "run_program", command="claude")
    with pytest.raises(ToolError, match="obsługa samego serwera"):
        call(harness, "run_program", command="docker")
    with pytest.raises(ToolError, match="wyłącznie interaktywny"):
        call(harness, "run_program", command="kdenlive")
    # Pełna ścieżka nie omija odmowy nazwy.
    with pytest.raises(ToolError, match="obsługa samego serwera"):
        call(harness, "run_program", command="/usr/bin/docker")
    with pytest.raises(ToolError, match="Nie ma programu"):
        call(harness, "run_program", command="nie-ma-takiego-programu")


def test_background_services_are_allowed() -> None:
    """Usługę skrypt uruchamia w tle i używa w tym samym wywołaniu — to nie powód odmowy."""
    for command in ("postgres", "qdrant", "valkey-server", "llama-server", "top", "lnav"):
        assert program_catalog.runnable(command) == "", command


@requires_sandbox
@pytest.mark.skipif(not Path("/etc/environment").is_file(), reason="Brak /etc/environment")
def test_script_sees_server_programs_by_name(harness: ToolHarness) -> None:
    """PATH procesu roboczego jest krótszy niż systemowy — w skrypcie liczy się ten drugi."""
    from nexus_agent.tools.program_runner import _system_environment

    system = _system_environment()
    expected = [
        name
        for name in ("python", "java", "go", "rustc")
        if shutil.which(name, path=system.get("PATH"))
    ]
    script = "; ".join(f"command -v {name} >/dev/null || echo BRAK-{name}" for name in expected)
    result = call(
        harness, "run_program", command="bash", arguments=["-c", script + "; echo koniec"]
    )
    assert result.data["wyjscie"] == "koniec"


@requires_sandbox
def test_text_file_names_without_paths(harness: ToolHarness) -> None:
    for name in ("../poza.txt", ".bashrc", "a/b.txt"):
        with pytest.raises(ToolError, match="bez ścieżki"):
            call(harness, "run_program", command="true", text_files={name: "x"})


def test_heavy_programs_go_through_queue() -> None:
    from nexus_agent.tools.program_heavy import _heavy

    assert _heavy("sd-cpp") and _heavy("blender") and _heavy("/danaco-nexus/danaco-programs/bin/whisperx")
    assert _heavy("ocr-vlm") and _heavy("/danaco-nexus/danaco-programs/bin/bielik-minitron") and _heavy("pllum")
    assert _heavy("moondream") and _heavy("bash", "t.sh", "madlad --tekst plik.txt")
    assert _heavy("/danaco-nexus/danaco-programs/srodowiska/awatar-musetalk/bin/python")
    # Ciężki model wołany ze skryptu bash też idzie przez kolejkę.
    assert _heavy("bash", "run.sh", "cd /danaco-nexus/danaco-programs/comfyui && .venv/bin/python main.py --cpu")
    assert _heavy(
        "/danaco-nexus/danaco-programs/srodowiska/wideo/bin/python", "/danaco-nexus/danaco-programs/practical-rife/x.py"
    )
    assert not _heavy("typst") and not _heavy("bash", "echo raport > wynik.txt")
    assert not _heavy("/danaco-nexus/danaco-programs/srodowiska/dzwiek/bin/python", "glosnosc.py")
    # Układ według dziedzin (ns341156) i nazwy środowisk z indeksu.
    assert _heavy("/danaco-nexus/danaco-programs/wideo/awatary/musetalk/srodowisko/bin/python")
    assert _heavy("/danaco-nexus/danaco-programs/dzwiek/lektor/f5/srodowisko/bin/python")
    assert _heavy("acestep-ace-lm", "--request", "podklad.json")
    assert _heavy("/danaco-nexus/danaco-programs/bin/acestep-ace-synth")
    assert _heavy("python (lektor-chatterbox)") and _heavy("python (obrazy)")
    assert _heavy(
        "bash", "skrypt.sh", "/danaco-nexus/danaco-programs/obraz/twarze/srodowisko/bin/python napraw.py"
    )
    assert not _heavy("/danaco-nexus/danaco-programs/dzwiek/python-dzwiek/srodowisko/bin/python", "glosnosc.py")
    assert not _heavy("python (dzwiek)") and not _heavy("python (narzedzia)")
    # Modele obrazu, OCR i mowy, render i SonarQube za nakładkami (weryfikacja katalogu 28.09.2026).
    assert _heavy("florence2") and _heavy("/danaco-nexus/danaco-programs/bin/pycaps") and _heavy("easyocr")
    assert _heavy("paddleocr", "pp_structurev3", "-i", "skan.png") and _heavy("python-paddleocr")
    assert _heavy("bash", "ocr.sh", "paddleocr ocr -i strona.png --lang pl")
    assert _heavy("pbrt", "scena.pbrt") and _heavy("python-bpy") and _heavy("NatronRenderer")
    assert _heavy("/danaco-nexus/danaco-programs/bin/sonarqube", "start")
    # Bez fałszywych trafień: lekki program o tym samym przedrostku, klient SonarQube, nazwy plików.
    assert not _heavy("pbrt-imgtool", "convert", "a.exr") and not _heavy("sonar-scanner")
    assert not _heavy("bash", "skrypt.sh", "cat wynik_easyocr.json raport-pycaps.txt")
    assert not _heavy("python (dzwiek)", "florence2_opis.py")


def test_model_lock_permissions_0644(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Plik blokady ciężkich modeli powstaje z prawami 0644 bez względu na umask.

    ``flock`` działa na deskryptorze tylko do odczytu, więc inne konto (przedsionek, sesja
    administratora) staje w tej samej kolejce bez prawa zapisu do wspólnego pliku w ``/dev/shm``.
    """
    import fcntl
    import os
    from types import SimpleNamespace

    from nexus_agent.tools.common import heavy_model

    file = tmp_path / "modele.lock"
    monkeypatch.setenv("DANACO_NEXUS_2_MODEL_LOCK", str(file))
    ctx = SimpleNamespace(check_cancelled=lambda: None, progress=lambda _text: None)
    for umask in (0o000, 0o077):
        file.unlink(missing_ok=True)
        previous = os.umask(umask)
        try:
            with heavy_model(ctx, "próba"):  # type: ignore[arg-type]
                assert file.stat().st_mode & 0o777 == 0o644, oct(umask)
                # Drugie otwarcie tylko do odczytu (tak otwiera plik inne konto) widzi zajętą
                # kolejkę.
                handle = os.open(file, os.O_RDONLY)
                try:
                    with pytest.raises(BlockingIOError):
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                finally:
                    os.close(handle)
        finally:
            os.umask(previous)
        # Po wyjściu z kolejki blokadę zajmuje deskryptor tylko do odczytu.
        handle = os.open(file, os.O_RDONLY)
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(handle)
    # Istniejący plik jest otwierany bez O_CREAT i bez zmiany praw (zmienia je operator).
    file.chmod(0o640)
    with heavy_model(ctx, "próba"):  # type: ignore[arg-type]
        assert file.stat().st_mode & 0o777 == 0o640


def test_catalog_entry_with_descriptive_name(registry_dir: Path, tmp_path: Path) -> None:
    """Rejestr serwera nazywa środowiska opisowo („python (dzwiek)”) — nazwa prowadzi do ścieżki."""
    from nexus_agent.tools.programs import _program

    srodowisko = tmp_path / "srodowiska" / "dzwiek" / "bin" / "python"
    srodowisko.parent.mkdir(parents=True)
    srodowisko.write_text("#!/bin/sh\n", encoding="utf-8")
    srodowisko.chmod(0o755)
    entries = [
        {"polecenie": "python (dzwiek)", "sciezka": str(srodowisko), "dzial": "grafika",
         "do_czego": "Dźwięk.", "kiedy_uzywac": ["dzwiek"]},
        {"polecenie": "comfyui (main.py)", "sciezka": str(tmp_path / "main.py"), "dzial": "grafika",
         "do_czego": "Przepływy obrazu.", "kiedy_uzywac": ["obraz"],
         "wywolanie": "cd /danaco-nexus/danaco-programs/comfyui && .venv/bin/python main.py --cpu"},
    ]  # fmt: skip
    (tmp_path / "main.py").write_text("print(1)\n", encoding="utf-8")
    (registry_dir / "srodowiska.json").write_text(
        json.dumps({"dzial": "x", "narzedzia": entries}), encoding="utf-8"
    )
    assert _program("python (dzwiek)") == str(srodowisko)
    with pytest.raises(ToolError, match="bash -c: cd /danaco-nexus/danaco-programs/comfyui"):
        _program("comfyui (main.py)")


@requires_sandbox
def test_program_given_by_full_path(harness: ToolHarness) -> None:
    script = ["-c", "echo $DISPLAY. > e.txt"]
    result = call(harness, "run_program", command="/usr/bin/bash", arguments=script)
    assert result.files[0].path.read_text(encoding="utf-8").strip() == "."
    with pytest.raises(ToolError, match="/danaco-nexus/danaco-programs"):
        call(
            harness,
            "run_program",
            command="/danaco/nexus/aplikacja/produkcja/konfiguracja/nexus.env",
        )
    with pytest.raises(ToolError, match="Nie ma programu"):
        call(harness, "run_program", command="/danaco-nexus/danaco-programs/nie-ma-takiego")


def test_symlink_to_nexus_service_unavailable_by_path_and_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dowiązanie w katalogu programów do usługi samego Nexusa (``USLUGI``) nie omija odmowy."""
    from nexus_agent.tools import programs

    directory, services = tmp_path / "programy", tmp_path / "uslugi"
    (services / "baza").mkdir(parents=True)
    directory.mkdir()
    for file in (services / "baza" / "serwer-bazy", directory / "zwykly-program"):
        file.write_text("#!/bin/sh\n", encoding="utf-8")
        file.chmod(0o755)
    (directory / "serwer-bazy").symlink_to("../uslugi/baza/serwer-bazy")
    monkeypatch.setattr(program_tools, "PROGRAM_DIRECTORIES", (f"{directory}/",))
    monkeypatch.setattr(program_tools, "_program_path", lambda: str(directory))
    monkeypatch.setattr(program_catalog, "SERVICES", services)
    monkeypatch.setattr(program_catalog, "REGISTRY", tmp_path / "bez-rejestru")

    with pytest.raises(ToolError, match="serwer-bazy: program niedostępny"):
        programs._program(str(directory / "serwer-bazy"))
    with pytest.raises(ToolError, match="serwer-bazy: program niedostępny"):
        programs._program("serwer-bazy")
    # Zwykły program z tego samego katalogu przechodzi — odmowę daje tylko cel w USLUGI.
    assert programs._program(str(directory / "zwykly-program")) == str(directory / "zwykly-program")
    assert programs._program("zwykly-program") == str(directory / "zwykly-program")


@requires_sandbox
def test_sandbox_sees_neither_code_secrets_nor_network(harness: ToolHarness) -> None:
    """Każdy klient dostaje tu powłokę — kod Nexusa, jego .env i sieć mają być poza zasięgiem."""
    # Pytest bramki trzyma katalog tymczasowy w repozytorium, więc sama droga do katalogu
    # roboczego jest w piaskownicy widoczna — sprawdzamy pliki, których widać nie permitted.
    script = (
        f"test -e {REPO}/backend/nexus/config.py && echo WIDZE-KOD; "
        f"test -e {REPO}/.env && echo WIDZE-ENV; "
        f"test -e {REPO}/deploy/wydania/zbuduj.sh && echo WIDZE-WDROZENIE; "
        "(exec 3<>/dev/tcp/1.1.1.1/443) 2>/dev/null && echo MAM-SIEC; "
        "env | grep -q '^DANACO_NEXUS_2_' && echo WIDZE-KONFIGURACJE; "
        "echo koniec"
    )
    result = call(harness, "run_program", command="bash", arguments=["-c", script])
    assert result.data["wyjscie"] == "koniec"


@requires_sandbox
def test_symlink_to_server_file_is_not_returned_as_result(harness: ToolHarness) -> None:
    script = (
        "ln -s /etc/passwd hasla.txt; "
        f"ln -s {REPO}/.env sekret.txt; "
        "mkdir .ukryty && echo x > .ukryty/a.txt; "
        "echo wynik > wynik.txt"
    )
    result = call(harness, "run_program", command="bash", arguments=["-c", script])
    assert [file.name for file in result.files] == ["wynik.txt"]


@requires_sandbox
def test_view_only_results_do_not_reach_conversation(harness: ToolHarness) -> None:
    """Próby i obrazy pośrednie agent ogląda w podglądach, ale nie zaśmiecają nimi rozmowy."""
    script = "magick -size 40x30 xc:red kanal_r.png"
    result = call(harness, "run_program", command="bash", arguments=["-c", script], to_view=True)
    assert result.files == []
    assert result.data["do_wgladu"] == ["kanal_r.png"]
    assert len(result.images) == 1


@requires_sandbox
def test_source_input_and_results(harness: ToolHarness, tmp_path: Path) -> None:
    """Plik użytkownika i plik napisany przez model leżą w katalogu roboczym; wraca tylko nowy."""
    data = tmp_path / "Dane klientów.csv"
    data.write_text("imie;miasto\nAnna;Łódź\nJan;Gdańsk\n", encoding="utf-8")
    result = call(
        harness,
        "run_program",
        command="bash",
        arguments=["zlicz.sh"],
        files=[harness.add(data)],
        text_files={"zlicz.sh": "wc -l < 'Dane klientów.csv' > wiersze.txt\n"},
    )
    assert [file.name for file in result.files] == ["wiersze.txt"]
    assert result.files[0].path.read_text(encoding="utf-8").strip() == "3"
    assert result.data["pliki_wejsciowe"] == ["Dane klientów.csv"]
    assert result.data["kod_wyjscia"] == 0


def test_file_name_stays_as_in_attachments_list() -> None:
    """Model zna nazwę z listy załączników — w katalogu roboczym ma być ta sama."""
    from nexus_agent.tools.programs import _input_name

    assert _input_name("Raport (final) — wersja 2.pdf") == "Raport (final) — wersja 2.pdf"
    assert _input_name("../../etc/passwd") == "_.._etc_passwd"
    assert _input_name(".bashrc") == "bashrc"
    assert _input_name("a\nb.txt") == "a_b.txt"
    assert _input_name("...") == "plik"


@requires_sandbox
def test_error_code_without_result_is_error_with_message(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="kodem 3: nie wyszło"):
        call(
            harness,
            "run_program",
            command="bash",
            arguments=["-c", "echo 'nie wyszło' >&2; exit 3"],
        )


@requires_sandbox
def test_huge_output_does_not_fill_memory(harness: ToolHarness) -> None:
    """60 MB na standardowe wyjście: do modelu wraca końcówka, a nie całość w pamięci procesu."""
    from nexus_agent.tools.program_results import MAX_OUTPUT

    result = call(
        harness,
        "run_program",
        command="bash",
        arguments=["-c", "head -c 60000000 /dev/zero | tr '\\0' a"],
    )
    assert 0 < len(result.data["wyjscie"]) <= MAX_OUTPUT + 1
    assert result.files == [], "dzienniki programu leżą w ukrytym katalogu domowym i nie wracają"


@requires_sandbox
def test_time_limit_names_program_not_sandbox(harness: ToolHarness) -> None:
    with pytest.raises(ToolError, match="bash przekroczył limit czasu"):
        call(harness, "run_program", command="bash", arguments=["-c", "sleep 30"], limit_s=10)


@requires_sandbox
def test_many_results_as_archive(harness: ToolHarness) -> None:
    script = "mkdir -p model/sparse; for i in $(seq 1 45); do echo $i > model/sparse/p$i.txt; done"
    with pytest.raises(ToolError, match="jako_zip"):
        call(harness, "run_program", command="bash", arguments=["-c", script])
    result = call(harness, "run_program", command="bash", arguments=["-c", script], as_zip=True)
    assert [file.name for file in result.files] == ["bash-wyniki.zip"]


@requires_sandbox
@requires_program("openscad")
def test_real_openscad_program_produces_stl(harness: ToolHarness) -> None:
    result = call(
        harness,
        "run_program",
        command="openscad",
        arguments=["-o", "kostka.stl", "kostka.scad"],
        text_files={"kostka.scad": "cube([10, 20, 30]);\n"},
    )
    assert [file.name for file in result.files] == ["kostka.stl"]
    assert "facet" in result.files[0].path.read_text(encoding="utf-8")


def test_writable_file_covers_toolchain(tmp_path: Path) -> None:
    """Blokada Fluttera: jeden plik do zapisu w katalogu tylko do odczytu — podpięty po nim."""
    source = tmp_path / "blokada"
    source.touch()
    target = tmp_path / "sdk" / "lockfile"
    target.parent.mkdir()
    target.touch()
    command = bwrap.command(
        "bwrap",
        ["true"],
        cwd=tmp_path,
        write=(tmp_path,),
        files=((source, target), (source, tmp_path / "brak")),
    )
    mounts = [
        i for i, part in enumerate(command) if part == "--bind" and command[i + 2] == str(target)
    ]
    assert len(mounts) == 1, "cel, którego nie ma, nie jest podpinany"
    tools = (
        command.index(str(bwrap_constants.TOOLCHAIN)) if bwrap_constants.TOOLCHAIN.is_dir() else -1
    )
    assert mounts[0] > tools, "podpięcie pliku musi iść po montowaniu tylko do odczytu"


@requires_sandbox
@pytest.mark.skipif(not program_path("flutter", "bin", "flutter").exists(), reason="Brak Fluttera")
def test_flutter_starts_in_sandbox(harness: ToolHarness) -> None:
    result = call(harness, "run_program", command="flutter", arguments=["--version"], limit_s=180)
    assert result.data["kod_wyjscia"] == 0 and "Flutter" in result.data["wyjscie"]


@requires_sandbox
def test_in_memory_database_file_is_not_returned_as_result(harness: ToolHarness) -> None:
    """Biblioteka programu zapisała „:memory:.ses” obok wyniku — w rozmowie wyglądało
    to na śmieć."""
    script = "echo x > ':memory:.ses'; echo wynik > wynik.txt"
    result = call(harness, "run_program", command="bash", arguments=["-c", script])
    assert [file.name for file in result.files] == ["wynik.txt"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
