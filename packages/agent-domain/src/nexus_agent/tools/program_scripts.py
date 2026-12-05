# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_scripts.py
# Responsibility:   Implements program_scripts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kontrola skryptów: które programy woła skrypt powłoki przekazany do ``run_program``."""

from __future__ import annotations

import os
import re
import shlex

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
)
from nexus_agent.tools.program_input import StartInput
from nexus_agent.tools.program_instructions import described

#: Polecenia powłoki, które w skrypcie są spoiwem, a nie programem do nauczenia się: obsługa
#: plików i tekstu, z której składa się prawie każdy skrypt. Wywołane wprost w ``run_program``
#: też wymagają opisu — zwolnienie dotyczy tylko poleceń wewnątrz skryptu.
SCRIPT_BINDER = frozenset(
    ["cd", "echo", "printf", "test", "[", "true", "false", "pwd", "mkdir", "rmdir", "ls", "cp", "mv", "rm", "ln", "cat", "touch", "chmod", "head", "tail", "wc", "sort", "uniq", "cut", "tr", "sleep", "basename", "dirname", "seq", "date", "tee", "find", "grep", "sed", "awk", "xargs", "stat", "du", "realpath", "readlink", "mktemp", "exit", "export", "set", "source", ".", "read", "wait", "kill", "trap", "shift", "local", "return", "unset"]
)

#: Powłoki: skrypt w ``-c`` i pliki skryptów z ``pliki_tekstowe`` sprawdza się polecenie po
#: poleceniu.
SHELL_NAMES = frozenset({"bash", "sh", "dash", "zsh"})


#: Polecenia, po których w skrypcie stoi kolejne polecenie: opcje z wartością i liczba argumentów
#: pozycyjnych przed nim (``timeout 60 ffmpeg …``, ``xvfb-run -a -s "…" krita …``).
WRAPPER: dict[str, tuple[frozenset[str], int]] = {
    "xvfb-run": (frozenset({"-s", "--server-args", "-n", "--server-num", "-e", "--error-file", "-f",
                            "--auth-file", "-p", "--xauth-protocol"}), 0),
    "env": (frozenset({"-u", "--unset", "-C", "--chdir"}), 0),
    "timeout": (frozenset({"-s", "--signal", "-k", "--kill-after"}), 1),
    "nice": (frozenset({"-n", "--adjustment"}), 0),
    "nohup": (frozenset(), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), 0),
    "time": (frozenset(), 0),
    "exec": (frozenset(), 0),
    "command": (frozenset(), 0),
}  # fmt: skip


#: Słowa powłoki, po których dalej stoi polecenie.
SHELL_WORDS = frozenset(
    {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done"}
)


_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


_SEPARATORS = frozenset(";&|()\n")


def _tokens(script: str) -> list[str]:
    """Słowa i separatory skryptu powłoki; cudzysłowy zostają w jednym słowie."""
    script = script.replace("\r", "").replace("\\\n", " ")
    lekser = shlex.shlex(script, posix=True, punctuation_chars=";&|()")
    # Koniec wiersza kończy polecenie, a „#” nie połyka wiersza: komentarz zjadałby też znak końca
    # wiersza i następne polecenie skleiłoby się z poprzednim, więc uszłoby uwagi.
    lekser.whitespace = " \t"
    lekser.commenters = ""
    try:
        return list(lekser)
    except ValueError:
        # Przy niedomkniętym cudzysłowie (na przykład apostrofie w tekście heredoc) funkcja zwraca
        # słowa odcinków między separatorami.
        return [
            word for segment in re.split(r"[;&|()\n]", script) for word in [*segment.split(), ";"]
        ]


def script_commands(script: str) -> set[str]:
    """Funkcja zwraca nazwy poleceń w pozycji polecenia skryptu powłoki, także w ``bash -c '…'`` i
    za ``xvfb-run``.

    Rozbiór jest przybliżony (bez heredoc i rozwinięć): nadmiar w wyniku to najwyżej prośba
    o opis programu, którego skrypt nie uruchamia, a nie przepuszczenie programu bez opisu.
    """
    result: set[str] = set()
    on_start = True
    wrapper: tuple[frozenset[str], int] | None = None
    option_value = False
    positional = 0
    shell = False
    script_c = False
    for word in _tokens(script):
        if word and set(word) <= _SEPARATORS:
            on_start, wrapper, shell, script_c = True, None, False, False
            continue
        if script_c:
            result |= script_commands(word)
            script_c = False
            continue
        if not on_start:
            script_c = shell and re.fullmatch(r"-[a-z]*c[a-z]*", word) is not None
            continue
        if wrapper is not None:
            options, _ = wrapper
            if option_value:
                option_value = False
                continue
            if word.startswith("-"):
                option_value = word in options
                continue
            if _ASSIGNMENT.match(word):
                continue
            if positional:
                positional -= 1
                continue
            wrapper = None
        if _ASSIGNMENT.match(word) or word in SHELL_WORDS:
            continue
        name = os.path.basename(word)
        if not name:
            continue
        result.add(name)
        if name in WRAPPER:
            wrapper = WRAPPER[name]
            positional = wrapper[1]
            continue
        on_start = False
        shell = name in SHELL_NAMES
    return result


def _shell_script(name: str, content: str) -> bool:
    first = content.lstrip().split("\n", 1)[0]
    shell = first.startswith("#!") and re.search(r"\b(ba|da|z)?sh\b", first) is not None
    return name.endswith((".sh", ".bash")) or shell


def call_programs(args: StartInput, program: str) -> set[str]:
    """Programy z rejestru, które uruchomi wywołanie: sam program i polecenia jego skryptów powłoki.

    Program podany ścieżką rozpoznaje się po ścieżce z rejestru albo po nazwie pliku. Skrypty
    w innych językach (Python, Node) sprawdza się tylko jako program, który je uruchamia.
    """
    programs = program_catalog.agent_programs()
    after_path = {os.path.realpath(w["sciezka"]): w["polecenie"] for w in programs.values()}
    command = args.command.strip()
    directly = programs.get(command) if "/" not in command else None
    name = directly["polecenie"] if directly else after_path.get(os.path.realpath(program), "")
    if not name and os.path.basename(command) in programs:
        name = programs[os.path.basename(command)]["polecenie"]
    result = {name} if name else set()
    in_script = script_commands(shlex.join([os.path.basename(command), *args.arguments]))
    if in_script & SHELL_NAMES:
        for file, content in args.text_files.items():
            if _shell_script(file, content) or file in args.arguments:
                in_script |= script_commands(content)
    in_script.discard(os.path.basename(command))
    result |= {programs[n]["polecenie"] for n in in_script - SCRIPT_BINDER if n in programs}
    return result


def _require_description(ctx: ToolContext, args: StartInput, program: str) -> None:
    """Wyjątek oznacza odmowę uruchomienia programu, którego opisu agent nie pobrał podczas
    zadania."""
    missing = sorted(call_programs(args, program) - described(ctx.run_id), key=str.lower)
    if missing:
        calls = ", ".join(f"program_instrukcja(nazwa='{name}')" for name in missing)
        raise ToolError(
            f"Najpierw pobierz opis: {calls}. Opis szczegółowy i instrukcję programu pobierasz "
            "obowiązkowo przed pierwszym użyciem programu w zadaniu; potem uruchom ponownie."
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
