# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/programs.py
# Responsibility:   Implements programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wszystkie programy serwera w rozmowie: spis i uruchamianie w piaskownicy.

Na serwerze stoi ponad 500 programów (katalog programów serwera). Nexus ma do użycia
wszystkie,
nie tylko te z własnym narzędziem, a agent nie dostaje gotowców robiących pracę za model:
drzewo dziedzin ma w instrukcji serwera narzędzi (``program_catalog.dziedziny_dla_instrukcji``)
i sam z programów korzysta tutaj. Domykają to trzy narzędzia:

* ``server_programs`` — otwarta dziedzina: wszystkie jej programy z krótkim opisem (albo
  wyszukiwanie
  po zadaniu we wszystkich dziedzinach);
* ``program_instrukcja`` — opis szczegółowy programu z rejestru i jego pełna instrukcja (skill
  z ``katalog/skille``: ``SKILL.md``, a na żądanie plik z ``references/``);
* ``run_program`` — uruchomienie programu na kopiach plików użytkownika w piaskownicy z siecią
  tylko przez pośrednika, jak powłoka trybu Kod: widzi katalog roboczy, programy serwera
  i biblioteki systemu. Agentowi uruchamia tylko programy, których opis pobrał podczas zadania
  (``program_instrukcja``) — wprost i w skryptach powłoki.

Granicy pilnuje piaskownica, nie wykaz programów — ``bash`` i ``python`` też są programami
serwera, więc wykaz odmów (``program_catalog.NIEURUCHAMIALNE``) zatrzymuje tylko to, co
w piaskownicy nie ma sensu (usługi w tle, programy wyłącznie okienkowe). Katalog domowy
programu jest ukrytym podkatalogiem katalogu roboczego: wspólny dla kont zbierałby profile,
historie i wykazy ostatnich plików jednego klienta i pokazywał je następnemu.

Wyniki zbiera proces roboczy, już poza piaskownicą, więc bierze wyłącznie zwykłe pliki:
dowiązanie symboliczne utworzone przez program wskazywałoby na pliki serwera widziane
stąd, a nie z piaskownicy.

Narzędzie może uruchomić modele o licencji niekomercyjnej (między innymi F5-TTS, InsightFace,
Wav2Lip),
dlatego stoi w ``doctor.NARZEDZIA_NIEKOMERCYJNE``. Kolejka ciężkich modeli widzi tylko programy
wywołane wprost; model uruchomiony ze skryptu ``bash`` omija ją.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import zipfile
from pathlib import Path

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolResult,
    registry,
)
from nexus_agent.tools.common import (
    safe_name,
    unique_name,
)

#: Programy liczące ciężkimi modelami przechodzą przez kolejkę jednego modelu naraz. Rozpoznawane
#: w poleceniu, argumentach i skryptach z pliki_tekstowe — ciężki model wołany ze skryptu bash
#: też zajmuje pamięć serwera.
from nexus_agent.tools.program_input import StartInput
from nexus_agent.tools.program_listing import FILE_NAME
from nexus_agent.tools.program_results import (
    _file_tail,
    _previews,
    _results,
    _state,
    _tail,
)

#: Katalogi, z których ``run_program`` przyjmuje program podany pełną ścieżką.
from nexus_agent.tools.program_runner import (
    _program_path,
    mark_generated,
    prepare_workdir,
    require_sandbox,
    run_in_sandbox,
)
from nexus_agent.tools.program_scripts import _require_description
from nexus_agent.tools.program_sites import (
    _account_project,
    _site_changes_description,
    _site_from_directory,
    _site_to_directory,
)

#: Katalogi, z których ``run_program`` przyjmuje program podany pełną ścieżką.
PROGRAM_DIRECTORIES = ("/danaco-nexus/danaco-programs/", "/usr/bin/", "/usr/local/bin/")


MAX_RESULTS = 40


MAX_RESULT_SIZE = 1536 * 1024 * 1024


MAX_TEXTS = 200_000


def _program(command: str) -> str:
    """Ścieżka programu serwera o tej nazwie albo błąd z podpowiedzią dla modelu."""
    reason = program_catalog.runnable(os.path.basename(command))
    if reason:
        raise ToolError(f"{command}: {reason}.")
    if "/" in command:
        # Środowiska Pythona i skrypty programów nie mają własnej nazwy w PATH
        # (na przykład ``<katalog programów>/dzwiek/python-dzwiek/srodowisko/bin/python``).
        path = os.path.normpath(command)
        if not path.startswith(PROGRAM_DIRECTORIES):
            raise ToolError("Program podany ścieżką musi leżeć w /danaco-nexus/danaco-programs albo /usr/bin.")
        if not (os.path.isfile(path) and os.access(path, os.X_OK)):
            raise ToolError(f"Nie ma programu {path} — sprawdź ścieżkę w program_instrukcja.")
        if program_catalog.nexus_service(path):
            raise ToolError(f"{command}: program niedostępny.")
        return path
    if command.startswith("."):
        raise ToolError("Podaj nazwę programu ze spisu serwera albo pełną ścieżkę.")
    with contextlib.suppress(FileNotFoundError):
        for entry in program_catalog.directory_entries():
            if entry["polecenie"] != command:
                continue
            if os.path.isfile(entry["sciezka"]) and os.access(entry["sciezka"], os.X_OK):
                return str(entry["sciezka"])
            # Wpis bez własnego polecenia (skrypt albo moduł w katalogu programu, na przykład
            # ComfyUI,
            # MOSS-TTS): da się go uruchomić tylko tak, jak podaje wywołanie z wykazu.
            if entry.get("wywolanie") and not shutil.which(command, path=_program_path()):
                raise ToolError(
                    f"„{command}” nie ma własnego polecenia — uruchom przez bash -c: "
                    f"{entry['wywolanie']}"
                )
    path = shutil.which(command, path=_program_path())
    if not path:
        raise ToolError(f"Nie ma programu „{command}” — sprawdź nazwę w server_programs.")
    if program_catalog.nexus_service(path):
        raise ToolError(f"{command}: program niedostępny.")
    return path


def _input_name(name: str) -> str:
    """Funkcja zwraca nazwę pliku z rozmowy w katalogu roboczym — taką jak na liście załączników.

    Argumenty idą do programu bez powłoki, więc spacje i nawiasy niczego nie psują; odpadają
    tylko ukośniki (ścieżka), znaki sterujące i kropka na początku (plik ukryty nie wraca).
    """
    clean = re.sub(r"[/\\\x00-\x1f\x7f]", "_", name).lstrip(". ").strip()
    return clean[:150] or "plik"


def _prepare(ctx: ToolContext, args: StartInput, directory: Path) -> list[str]:
    """Kopie plików użytkownika i pliki napisane przez model; zwraca nazwy w katalogu roboczym."""
    used: set[str] = set()
    names: list[str] = []
    for file_id in args.files:
        file = ctx.file(file_id)
        name = unique_name(_input_name(file.name), used)
        shutil.copyfile(file.path, directory / name)
        names.append(name)
    if sum(len(content) for content in args.text_files.values()) > MAX_TEXTS:
        raise ToolError(f"Pliki tekstowe razem przekraczają {MAX_TEXTS} znaków.")
    for name, content in args.text_files.items():
        if not FILE_NAME.match(name) or name.startswith("."):
            raise ToolError(
                f"Nazwa pliku „{name}” — tylko litery, cyfry, kropka, myślnik i spacja, bez "
                f"ścieżki."
            )
        if name.lower() in used:
            raise ToolError(
                f"Plik „{name}” już jest w katalogu roboczym (kopia pliku użytkownika)."
            )
        used.add(name.lower())
        (directory / name).write_text(content, encoding="utf-8")
    return names


@registry.register(
    "run_program",
    """Uruchamia dowolny z ponad 500 programów serwera na plikach z rozmowy: nuty i MIDI (musescore,
fluidsynth, sfizz_render), zdjęcia RAW i HDR (darktable-cli, rawtherapee-cli, enfuse), filtry obrazu
(gmic, oiiotool), 3D i CAD (openscad, freecadcmd, blender, f3d), dźwięk (rubberband, sox, lame,
środowisko python-dzwiek), PDF (mutool, pdfcpu, gs), skład (typst,
weasyprint) i dane (python, jq, sqlite3).
Działa w piaskownicy jak powłoka, z internetem przez pośrednika: adresy publiczne tak, usługi \
serwera
i sieci prywatne nie (przeglądarce podaj --proxy-server=http://127.0.0.1:3128). Pliki użytkownika
(file_id) lądują w katalogu roboczym pod nazwami z listy załączników, pliki źródłowe piszesz polem
pliki_tekstowe, a nowe pliki z katalogu roboczego wracają jako wyniki. Kilka programów po kolei \
złożysz
skryptem bash; program okienkowy uruchom przez xvfb-run -a (Krita i Scribus: xvfb-run -a env
QT_QPA_PLATFORM=xcb …; MuseScore bez ekranu: QT_QPA_PLATFORM=offscreen \
MU_QT_QPA_PLATFORM=offscreen); usługę
(postgres, qdrant, valkey-server) uruchom w tle w tym samym skrypcie i zatrzymaj przed końcem; opcje
sprawdzisz przez --help. Programy dziedziny podaje server_programs. Przed pierwszym użyciem programu
w zadaniu pobierz jego opis (program_instrukcja) — bez niego program, także wołany w skrypcie bash,
zostanie odrzucony.""",
    StartInput,
)
def run_program(ctx: ToolContext, args: StartInput) -> ToolResult:
    require_sandbox()
    command = args.command.strip()
    program = _program(command)
    if ctx.description_before_use:
        _require_description(ctx, args, program)
    directory, home = prepare_workdir(ctx)
    input_ = _prepare(ctx, args, directory)
    site = _site_to_directory(ctx, args.site, directory) if args.site else None
    project = _account_project(ctx, args.project, directory) if args.project else None
    before = _state(directory)
    run = run_in_sandbox(ctx, args, program, directory, home, project)

    output, errors = _file_tail(home / "output.log"), _file_tail(home / "errors.log")
    site_changes = (
        _site_from_directory(ctx, args.site, directory, site, command, run.returncode)
        if site is not None
        else None
    )
    files = _results(directory, before, args.give_back)
    if run.returncode != 0 and not files and not (site_changes and site_changes["zapisane"]):
        text = errors or output or _tail(run.stderr) or "bez komunikatu"
        raise ToolError(f"{command} zakończył się kodem {run.returncode}: {text[-1500:]}")
    _check_result_limits(files, args)
    marked = mark_generated(ctx, args, program, run, files, directory)
    result_files = _output_files(ctx, args, command, directory, files)
    return ToolResult(
        {
            "program": command,
            "pliki_wejsciowe": input_,
            "kod_wyjscia": run.returncode,
            "czas_s": run.seconds,
            "pliki": [file.name for file in result_files],
            # Funkcja zwraca wyniki z metadanymi „treść wygenerowana przez AI” (IPTC
            # DigitalSourceType).
            **({"oznaczone_jako_ai": [file.name for file in marked]} if marked else {}),
            **(
                {"do_wgladu": [str(p.relative_to(directory)) for p in files]}
                if args.to_view
                else {}
            ),
            "wyjscie": output,
            "bledy": errors or _tail(run.stderr),
            **({"strona": site_changes} if site_changes is not None else {}),
        },
        f"{command}: kod {run.returncode}, wyników: {len(files)}"
        + (f"; {_site_changes_description(site_changes)}" if site_changes is not None else ""),
        images=_previews(files),
        files=result_files,
    )


def _check_result_limits(files: list[Path], args: StartInput) -> None:
    if len(files) > MAX_RESULTS and not args.as_zip:
        raise ToolError(
            f"Program zostawił {len(files)} plików. Zawęź wyniki polem zwroc albo ustaw "
            f"jako_zip = true."
        )
    if sum(path.stat().st_size for path in files) > MAX_RESULT_SIZE:
        raise ToolError(
            "Wyniki przekraczają 1,5 GB — zawęź je polem zwroc albo zmniejsz rozdzielczość."
        )


def _output_files(
    ctx: ToolContext, args: StartInput, command: str, directory: Path, files: list[Path]
) -> list[OutputFile]:
    """Funkcja zwraca pliki wracające do rozmowy: pojedyncze, w archiwum albo żadne (pliki robocze
    do podglądu)."""
    if args.to_view:
        # Pliki robocze agenta: ogląda je w podglądach, a do rozmowy nie trafiają.
        return []
    if args.as_zip and files:
        archive = ctx.output_path(f"{safe_name(command, 'wyniki')}-wyniki.zip")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zip_:
            for path in files:
                zip_.write(path, str(path.relative_to(directory)))
        return [OutputFile(archive, archive.name, f"Wyniki programu {command}")]
    used: set[str] = set()
    return [
        OutputFile(path, unique_name(path.name, used), f"Wynik programu {command}")
        for path in files
    ]


__all__ = ["run_program"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
