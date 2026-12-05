# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/sandbox/bwrap.py
# Responsibility:   Implements bwrap.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Piaskownica procesu CLI: agent widzi wyłącznie przestrzeń użytkownika.

Instrukcja trybu mówiła agentowi, żeby nie wychodził poza katalog projektu, ale to było
ograniczenie „w dobrej wierze” — narzędzia ``Read`` i ``Bash`` przyjmują ścieżki
bezwzględne, więc sesja programistyczna mogła przeczytać kod samego Nexusa, cudze
projekty na serwerze i pliki producenta. Tutaj to samo ograniczenie egzekwuje jądro:
proces CLI startuje w osobnej przestrzeni montowań (``bwrap``), w której po prostu nie ma
czego czytać.

Co widać w środku:

* ``/usr`` tylko do odczytu — biblioteki systemowe;
* z ``/etc`` wyłącznie wykaz ``ETC_DOZWOLONE`` (certyfikaty, kroje, konsolidator, DNS, klucze
  darmowych API w ``/etc/danaco/klucze``) oraz generowane ``passwd``, ``group`` i ``hosts`` —
  konfiguracji serwera i jego usług nie widać;
* katalog programów serwera tylko do odczytu — łańcuch narzędzi (node, python, git, pnpm,
  linters), bez którego moduł Kod nie miałby czym budować ani testować; pliki z sekretami
  w nim (``.env`` wydań wzorcowych, ``gh.env``, dane logowania do rejestrów) są zasłonięte
  pustym plikiem (``pliki_sekretow``);
* katalog projektu użytkownika, profil sesji CLI i katalog roboczy zadania — do zapisu.

Czego nie widać: katalogu z kodem Nexusa, pozostałych projektów na serwerze, katalogu
domowego producenta, kluczy serwera (poza kluczami darmowych API), wydań, kopii i danych innych
kont. Tych ścieżek nie da się odczytać ani wymienić, bo w tej przestrzeni montowań nie istnieją.

Sieci hosta też nie widać: proces dostaje własną, pustą przestrzeń sieciową, więc usługi
na pętli zwrotnej serwera — API, Qdrant, chmura, API Caddy — są poza zasięgiem. Internet idzie
wyłącznie przez pośrednika sieci (``posrednik_sieci.Lacze``), tą samą drogą dla procesu CLI
agenta, terminala modułu Kod i ``run_program``. Sieć hosta (``--share-net``) zostaje wyjściem
awaryjnym dla CLI i terminala (``DANACO_NEXUS_2_SANDBOX_NETWORK=host``). Polecenia sieciowe w trybie
Kod
ograniczają dodatkowo reguły CLI.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from nexus_agent.sandbox import bwrap_constants, bwrap_secrets
from nexus_agent.sandbox.bwrap_constants import (
    ACCOUNT_MEMORY,
    DNS_RUNTIME,
    HOST_NAME,
    PRLIMIT,
    SERVER_MEMORY,
    SYSTEM_LINKS,
    SYSTEM_RO,
)
from nexus_agent.sandbox.bwrap_overlay import Overlay
from nexus_agent.sandbox.bwrap_runtime import _etc_mounting, _write_directories
from nexus_agent.sandbox.bwrap_secrets import empty_file, secret_files
from nexus_agent.sandbox.sandbox_environment import base_environment

if TYPE_CHECKING:
    from nexus_agent.sandbox.network_proxy import Join


def bwrap_environment() -> dict[str, str]:
    """Funkcja zwraca środowisko samego procesu ``bwrap``.

    ``--clearenv`` czyści środowisko programu, ale nie procesu ``bwrap``, który w piaskownicy
    jest procesem 1: jego ``/proc/1/environ`` czyta każde polecenie agenta. Proces roboczy
    przekazywał tu całe swoje środowisko (adres bazy, ścieżki do kluczy, token CLI).
    """
    return {"PATH": "/usr/bin:/bin"}


def _base_arguments(program: str, network: bool) -> list[str]:
    """Funkcja zwraca argumenty izolujące przestrzenie, ``/proc``, ``/dev`` i pusty ``/tmp`` oraz
    ``/run``."""
    args = [
        program,
        "--unshare-all",
        # Środowisko procesu roboczego zostaje za progiem: ``--clearenv`` odcina wszystko,
        # a do środka wchodzi wyłącznie to, co poda ``process_environment``.
        "--clearenv",
        # Proces ginie razem z serwerem – po awarii nie zostaje osierocona sesja CLI.
        "--die-with-parent",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/run",
        # Katalog gniazd użytkownika: gpg-agent zakłada w nim gniazda, a bez niego — w katalogu
        # GNUPGHOME, którego ścieżka w katalogu zadania przekracza 108 bajtów gniazda.
        "--perms",
        "0700",
        "--dir",
        f"/run/user/{os.getuid()}",
    ]
    # Domyślnie własna przestrzeń sieciowa bez łącza: pętla zwrotna serwera jest poza zasięgiem,
    # a internet daje wyłącznie ``proxy``. Sieć hosta służy tylko jako wyjście awaryjne.
    if network:
        args.insert(2, "--share-net")
    return args


def _system_mounts() -> list[str]:
    """Funkcja zwraca montowania: biblioteki systemowe, ``/etc``, nazwa hosta i dowiązania —
    wszystko tylko do odczytu."""
    args: list[str] = []
    # ``/etc/resolv.conf`` jest tu dowiązaniem do ``/run/systemd/resolve``; bez tego katalogu
    # w piaskownicy nie działa rozwiązywanie nazw, czyli nie działa ani silnik, ani sieć narzędzi.
    if DNS_RUNTIME.is_dir():
        args += ["--ro-bind", str(DNS_RUNTIME), str(DNS_RUNTIME)]
    for directory in SYSTEM_RO:
        if Path(directory).is_dir():
            args += ["--ro-bind", directory, directory]
    args += _etc_mounting()
    args += ["--hostname", HOST_NAME]
    for target, symlink in SYSTEM_LINKS:
        if Path(symlink).is_symlink():
            args += ["--symlink", target, symlink]
    return args


def _toolchain_mounts() -> list[str]:
    """Funkcja zwraca montowania łańcucha narzędzi serwera tylko do odczytu, z zasłoniętymi plikami
    sekretów."""
    toolchain = bwrap_constants.TOOLCHAIN
    if not toolchain.is_dir():
        return []
    args = ["--ro-bind", str(toolchain), str(toolchain)]
    if bwrap_secrets.enabled_masking():
        # Po montażu łańcucha: pusty plik przykrywa plik z sekretem pod tą samą ścieżką.
        empty = str(empty_file())
        for file in secret_files(toolchain):
            if file.is_file() and not file.is_symlink():
                args += ["--ro-bind", empty, str(file)]
    return args


def _read_mounts(read: tuple[Path, ...], empty_dirs: tuple[Path, ...]) -> list[str]:
    """Funkcja zwraca dodatkowe katalogi tylko do odczytu oraz puste ``tmpfs`` przed katalogami
    zapisu."""
    args: list[str] = []
    for directory in read:
        if directory and directory.is_dir():
            full = directory.resolve()
            args += ["--ro-bind", str(full), str(full)]
            if full == SERVER_MEMORY and ACCOUNT_MEMORY.is_dir():
                args += ["--tmpfs", str(ACCOUNT_MEMORY)]
    for directory in empty_dirs:
        args += ["--tmpfs", str(directory.resolve())]
    return args


def _file_mounts(files: tuple[tuple[Path, Path] | Overlay, ...]) -> list[str]:
    """Funkcja zwraca podpięcia plików i katalogów zapisywalnych oraz warstwy overlay
    (``sdk_write``).

    Po montowaniach tylko do odczytu: podpięcie pliku albo katalogu przykrywa jego odpowiednik
    z łańcucha, a warstwa overlay daje zapis nad katalogiem programu.
    """
    args: list[str] = []
    for slot in files:
        if isinstance(slot, Overlay):
            if slot.target.is_dir() and slot.upper.is_dir() and slot.work.is_dir():
                args += [
                    "--overlay-src",
                    str(slot.target),
                    "--overlay",
                    str(slot.upper.resolve()),
                    str(slot.work.resolve()),
                    str(slot.target),
                ]
            continue
        source, target = slot
        if (source.is_file() or source.is_dir()) and target.exists():
            args += ["--bind", str(source.resolve()), str(target)]
    return args


def _environment_arguments(
    process_environment: dict[str, str] | None, proxy: Join | None
) -> list[str]:
    """Funkcja zwraca zmienne widoczne w środku: komplet z serwera albo wykaz podstawowy, plus adres
    pośrednika."""
    variables = dict(process_environment or base_environment())
    if proxy is not None:
        # Adres przekaźnika wygrywa z tym, co przyszło z serwera — innego pośrednika w pustej
        # przestrzeni sieciowej i tak nie widać.
        variables.update(proxy.variables)
        if "MAVEN_OPTS" in variables:
            from nexus_agent.sandbox.network_proxy import MAVEN_VIA_PROXY

            variables["MAVEN_OPTS"] = f"{variables['MAVEN_OPTS']} {MAVEN_VIA_PROXY}".strip()
    args: list[str] = []
    for name, value in variables.items():
        args += ["--setenv", name, value]
    return args


def command(
    program: str,
    cli_command: list[str],
    *,
    cwd: Path,
    write: tuple[Path, ...],
    read: tuple[Path, ...] = (),
    network: bool = False,
    proxy: Join | None = None,
    process_environment: dict[str, str] | None = None,
    files: tuple[tuple[Path, Path] | Overlay, ...] = (),
    directories_only_read: tuple[tuple[Path, Path], ...] = (),
    empty_dirs: tuple[Path, ...] = (),
) -> list[str]:
    """Owija polecenie CLI w ``bwrap``.

    ``write`` to katalogi, w których agent ma pracować (projekt, profil sesji, katalog roboczy
    zadania); ``read`` to dodatkowe katalogi tylko do odczytu; ``network`` wpuszcza proces do sieci
    hosta — wyłącznie wyjście awaryjne, domyślnie przestrzeń sieciowa jest pusta; ``proxy``
    (``network_proxy.Join``) daje internet przez pośrednika: katalog łącza do zapisu, zmienne
    ``HTTP(S)_PROXY`` i start przekaźnika przed poleceniem — nie łączy się z ``network``;
    ``process_environment`` to komplet zmiennych widocznych w środku — bez niego wchodzi sam wykaz
    z ``base_environment()``; ``files`` to pary (plik albo katalog zapisywalny, ścieżka w środku)
    i warstwy ``Overlay`` dla programów, które piszą w swoim katalogu tylko do odczytu (blokada
    i wtyczka Gradle Fluttera, ``lighthouse/.tmp`` — ``sdk_write``) — cel musi istnieć;
    ``directories_only_read`` to pary (katalog, punkt montowania w środku) — projekt modułu Kod
    widziany w katalogu roboczym ``run_program``, bez prawa zapisu (punkt montowania musi istnieć).
    Pozostałe katalogi pojawiają się w piaskownicy pod tymi samymi ścieżkami, więc ani polecenie
    CLI, ani konfiguracja MCP nie wymagają tłumaczenia ścieżek. ``empty_dirs`` to katalogi widoczne
    w środku jako pusty, zapisywalny ``tmpfs`` — przed katalogami zapisu, więc katalog zapisu
    wewnątrz nich zostaje (profil CLI: zapisy sesji tylko tego projektu, bez tokenu i cudzych
    rozmów).
    """
    if network and proxy is not None:
        # Przekaźnik w sieci hosta zająłby port pętli zwrotnej serwera i niczego by nie chronił.
        raise ValueError("Sieć hosta i pośrednik sieci wykluczają się.")
    args = _base_arguments(program, network)
    args += _system_mounts()
    args += _toolchain_mounts()
    args += _read_mounts(read, empty_dirs)
    for directory in _write_directories((*write, proxy.directory) if proxy is not None else write):
        args += ["--bind", str(directory), str(directory)]
    args += _file_mounts(files)
    # Po katalogach zapisu: katalog tylko do odczytu przykrywa pusty punkt montowania w nich.
    for source, target in directories_only_read:
        if source.is_dir() and target.is_dir():
            args += ["--ro-bind", str(source.resolve()), str(target)]
    # Ścieżki muszą być bezwzględne: w piaskownicy nie ma katalogu bieżącego procesu
    # roboczego, więc ścieżka względna wskazywałaby tam, gdzie nic nie zamontowano.
    args += _environment_arguments(process_environment, proxy)
    if proxy is not None:
        cli_command = proxy.command(cli_command)
    args += ["--chdir", str(cwd.resolve()), "--"]
    # Całe drzewo procesów ma twardy limit zrzutu pamięci 0: ``core_pattern`` serwera to ``core``,
    # więc zrzut procesu CLI wylądowałby w katalogu projektu razem z tokenem z jego pamięci,
    # a miękki limit polecenie agenta podniesie sobie przez ``prlimit --pid``.
    if Path(PRLIMIT).is_file():
        args += [PRLIMIT, "--core=0:0", "--"]
    return [*args, *cli_command]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
