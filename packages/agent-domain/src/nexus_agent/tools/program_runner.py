# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_runner.py
# Responsibility:   Implements program_runner.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Uruchomienie programu w piaskownicy: katalog roboczy, środowisko, wykonanie i
oznaczanie wyników."""

from __future__ import annotations

import contextlib
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_overlay,
    bwrap_runtime,
    network_proxy,
    provenance,
    sandbox_environment,
)
from nexus_agent.tools.base import ToolContext, ToolError
from nexus_agent.tools.common import heavy_model
from nexus_agent.tools.program_heavy import _heavy
from nexus_agent.tools.program_input import StartInput
from nexus_agent.tools.program_results import PROJECT_DIRECTORY

#: Wszystkie kody wyjścia wracają do modelu: wiele programów kończy się kodem różnym od zera
#: przy samych ostrzeżeniach. Błędem jest dopiero brak wyniku, sygnał albo limit czasu.
ALL_CODES = tuple(range(256))

REAL_RM = "/usr/bin/rm"


#: Stała określa limit czasu jednego kroku oznaczania wyników jako treści AI (``pochodzenie``).
MARKING_S = 120


SHELL_BINARY = "/usr/bin/bash"


#: Wyjście programu idzie do plików w ukrytym katalogu domowym, a nie do potoku: potok
#: trzymałby całe wyjście w pamięci procesu roboczego (``cat`` dużego pliku, ``yes``).
#: Przekaźnik pośrednika sieci startuje wcześniej — w poleceniu z ``network_proxy.Join``.
REDIRECT = 'exec "$0" "$@" >"$HOME/output.log" 2>"$HOME/errors.log"'


#: Stała opisuje środowisko systemu (``sandbox_environment.program_environment``): pełny PATH i
#: położenia SDK.
#: Proces
#: roboczy ma krótszy PATH, więc skrypt nie znajdował po nazwie między innymi pythona, javy,
#: blendera
#: i narzędzi Rusta, a ``rustup`` bez ``RUSTUP_HOME`` nie wybierał wersji.
_system_environment = sandbox_environment.system_environment


#: Stała wymienia pamięci podręczne serwera (modele, moduły Go, wspólne zależności Gradle i Mavena)
#: — tylko do odczytu.
CACHE_MEMORY = bwrap_constants.SERVER_MEMORY


def _program_path() -> str:
    """PATH, w którym szuka się programów: systemowy, a bez niego — procesu roboczego."""
    return _system_environment().get("PATH") or sandbox_environment.base_environment()["PATH"]


def _without_acl(directory: Path) -> None:
    """Zdejmuje ACL z katalogu roboczego, żeby nowe pliki ich nie dziedziczyły.

    Dysk serwera ma domyślne ACL z grupami, których w przestrzeni użytkownika piaskownicy nie ma.
    Program, który kopiuje uprawnienia pliku (``sed -i``, ``cp -p``, ``rsync -a``), kończył się
    wtedy błędem „Invalid argument” — na plikach strony i na każdym innym pliku roboczym.
    """
    for name in ("system.posix_acl_default", "system.posix_acl_access"):
        with contextlib.suppress(OSError):
            os.removexattr(directory, name)


@dataclass
class ProgramRun:
    """Klasa przechowuje wynik jednego uruchomienia programu w piaskownicy."""

    returncode: int
    stderr: str
    seconds: float
    bwrap_binary: str
    environment: dict[str, str]


def require_sandbox() -> None:
    """Programy serwera działają wyłącznie w piaskownicy — bez niej odmowa."""
    if not bwrap_runtime.available():
        raise ToolError(
            "Programy serwera uruchamiam wyłącznie w piaskownicy, a ta nie działa na tym serwerze. "
            "Zgłoś to — do czasu naprawy tego nie zrobię."
        )


def prepare_workdir(ctx: ToolContext) -> tuple[Path, Path]:
    """Funkcja tworzy katalog roboczy zadania i ukryty katalog domowy programu (z ``rm`` i
    nakładkami nazw)."""
    directory = ctx.output_path("work").parent / "work"
    home = directory / ".home"
    home.mkdir(parents=True)
    _without_acl(directory)
    _without_acl(home)
    # ``rm`` serwera przenosi pliki do kosza /danaco/kosz, którego w piaskownicy nie ma — tu
    # katalog roboczy i tak znika po zadaniu, więc kasowanie ma być zwykłym kasowaniem.
    (home / ".bin").mkdir()
    (home / ".bin" / "rm").symlink_to(REAL_RM)
    # Programy pod nazwą zastępczą (program_catalog) — skrypt woła je tak jak w wykazie dziedziny.
    with contextlib.suppress(FileNotFoundError):
        for entry in program_catalog.directory_entries():
            if entry.get("prawdziwe"):
                (home / ".bin" / entry["polecenie"]).symlink_to(entry["sciezka"])
    return directory, home


def _program_variables(home: Path, memory: Path | None) -> dict[str, str]:
    """Funkcja zwraca zmienne środowiska programu: katalog domowy, tryb offline modeli i PATH z
    ``.bin``."""
    extra = {
        **sandbox_environment.program_environment(home, memory=memory),
        "HOME": str(home),
        # Krótki ``/tmp`` z piaskownicy: gniazda (Chromium, Xvfb) mają limit 108 bajtów ścieżki.
        "TMPDIR": "/tmp",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        # Piaskownica Chromium w Electronie wymaga uprawnień, których w bwrap nie ma.
        "ELECTRON_DISABLE_SANDBOX": "1",
        # Chrome z --no-sandbox, także wołany po nazwie (``.bin`` stoi pierwszy w PATH).
        **bwrap_overlay.chrome_overlay(home / ".bin"),
    }
    # Wspólny ekran serwera (Xvfb :99) jest poza piaskownicą i nie może być dzielony między
    # konta; program okienkowy dostaje własny ekran przez xvfb-run -a.
    for name in ("DISPLAY", "XAUTHORITY"):
        extra.pop(name, None)
    extra["PATH"] = f"{home / '.bin'}:{_program_path()}"
    return extra


def _prepare_environment(
    ctx: ToolContext, home: Path
) -> tuple[Path | None, dict[str, str], tuple[Any, ...]]:
    """Funkcja zwraca pamięć budów konta, zmienne środowiska programu i podpięcia zapisu SDK."""
    # Konto próbne bez trwałej pamięci budów trzyma zależności w katalogu zadania.
    memory = (
        None
        if ctx.guest
        else sandbox_environment.build_memory(ctx.settings.cache_dir, ctx.owner_id)
    )
    (home / ".bazelrc").write_text(sandbox_environment.bazelrc(memory), encoding="utf-8")
    extra = _program_variables(home, memory)
    # Gradle bierze przekaźnik sieci z gradle.properties (network_proxy.JAVA_PROPERTIES).
    sandbox_environment.gradle_settings(Path(extra["GRADLE_USER_HOME"]))
    # Funkcja kieruje zapis Fluttera (blokada, katalogi robocze wtyczki Gradle) do katalogu zadania
    # — bez kopii programu.
    return memory, extra, bwrap_overlay.sdk_write(home)


def run_in_sandbox(
    ctx: ToolContext,
    args: StartInput,
    program: str,
    directory: Path,
    home: Path,
    project: Path | None,
) -> ProgramRun:
    """Uruchamia program w ``bwrap`` z siecią tylko przez pośrednika.

    Wyjście programu trafia do plików w katalogu ``home``.
    """
    command = args.command.strip()
    bwrap_binary = bwrap_runtime.find_bwrap()
    memory, extra, copies = _prepare_environment(ctx, home)
    # Sieć tylko przez pośrednika: adresy publiczne na dozwolonych portach tak, usługi i adresy
    # serwera nie — tą samą drogą, którą idą proces CLI agenta i terminal modułu Kod.
    join = network_proxy.Join()
    call = bwrap.command(
        bwrap_binary,
        [SHELL_BINARY, "-c", REDIRECT, program, *args.arguments],
        cwd=directory,
        write=(directory, *((memory,) if memory else ())),
        read=(CACHE_MEMORY,),
        proxy=join,
        process_environment=sandbox_environment.base_environment(extra),
        files=copies,
        directories_only_read=((project, directory / PROJECT_DIRECTORY),) if project else (),
    )
    heavy = _heavy(program, command, *args.arguments, *args.text_files.values())
    queue = heavy_model(ctx, f"Program {command}") if heavy else contextlib.nullcontext()
    start = time.monotonic()
    try:
        with queue, join:
            ctx.progress(f"Uruchamiam {command}…")
            # Środowisko serwera MCP nie wchodzi nawet do procesu bwrap (w środku to ``/proc/1``).
            result = ctx.run_command(
                call,
                timeout=args.limit_s,
                cwd=directory,
                env=bwrap.bwrap_environment(),
                accepted_codes=ALL_CODES,
            )
    except ToolError as error:
        # Komunikat nazywa program, a nie piaskownicę, w której działał.
        raise ToolError(str(error).replace(bwrap_binary, command)) from None
    finally:
        # Katalog łącza znika także wtedy, gdy kolejka ciężkich modeli nie wpuściła programu.
        join.close()
    return ProgramRun(
        result.returncode,
        result.stderr,
        round(time.monotonic() - start, 1),
        bwrap_binary,
        extra,
    )


def mark_generated(
    ctx: ToolContext,
    args: StartInput,
    program: str,
    run: ProgramRun,
    files: list[Path],
    directory: Path,
) -> list[Path]:
    """Obraz, wideo i dźwięk z programu generatywnego wracają ze znacznikiem pochodzenia IPTC.

    Wymaga tego AI Act, art. 50 ust. 2. Oznaczanie działa w tej samej piaskownicy co program.
    Zwraca pliki, które dostały znacznik (pusta lista, gdy program nie jest generatywny).
    """
    command = args.command.strip()
    if not files or args.to_view:
        return []
    if not provenance.generative(program, command, *args.arguments, *args.text_files.values()):
        return []

    def in_sandbox(arguments: list[str]) -> int:
        marking_call = bwrap.command(
            run.bwrap_binary,
            arguments,
            cwd=directory,
            write=(directory,),
            process_environment=sandbox_environment.base_environment(run.environment),
        )
        return ctx.run_command(
            marking_call,
            timeout=MARKING_S,
            cwd=directory,
            env=bwrap.bwrap_environment(),
            accepted_codes=ALL_CODES,
        ).returncode

    ctx.progress("Oznaczam wyniki jako treść wygenerowaną przez AI…")
    return provenance.mark(files, directory, in_sandbox)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
