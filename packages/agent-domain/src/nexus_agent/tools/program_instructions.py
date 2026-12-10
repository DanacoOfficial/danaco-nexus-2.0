# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/program_instructions.py
# Responsibility:   Implements program_instructions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykaz programów serwera, opis programu i obowiązek jego pobrania przed użyciem."""

from __future__ import annotations

import difflib
import threading
import uuid
from pathlib import Path
from typing import Any

from pydantic import Field

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.programs import machine_catalog
from nexus_agent.tools.base import (
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    registry,
)

#: Najwięcej znaków instrukcji w jednej odpowiedzi; dłuższą model czyta dalej polem ``od``.
MAX_INSTRUCTIONS = 40_000


#: Katalogi skilla, których pliki nie są instrukcją (próbki z testów autora skilla).
SKIPPED_IN_SKILL = frozenset({"proby"})


MAX_EXTRA = 50


class InstructionsInput(ToolInput):
    name: str = Field(
        min_length=1,
        max_length=100,
        description="Nazwa programu z dziedziny (np. magick, darktable-cli, sox) albo id \
instrukcji "
        "wspólnej kilku programów (pole `instrukcja` w odpowiedzi, np. postgresql).",
    )
    file: str = Field(
        "",
        max_length=160,
        description="Plik dodatkowy instrukcji z listy `dodatkowe` (np. references/opcje.md). \
Puste — główna "
        "instrukcja (SKILL.md).",
    )
    od: int = Field(
        0,
        ge=0,
        le=10_000_000,
        description="Od którego znaku czytać (dalszy ciąg długiej instrukcji).",
    )


def _hidden_instructions(instructions: program_catalog.Skills) -> set[str]:
    """Stała wymienia id instrukcji programów ukrytych przed agentem (silnik agenta, kosz, serwer
    poczty)."""
    return {
        program_catalog.commands_key(name) for name in program_catalog.HIDDEN
    } | instructions.hidden


def _visible_commands(instructions: program_catalog.Skills) -> list[str]:
    """Polecenia z instrukcją, które wolno podpowiedzieć — bez wskazujących instrukcję ukrytą."""
    hidden = _hidden_instructions(instructions)
    return sorted(
        key for key, id_ in instructions.commands.items() if key not in hidden and id_ not in hidden
    )


def _instructions_directory(instructions: program_catalog.Skills, name: str) -> tuple[str, Path]:
    """Id i katalog skilla dla nazwy programu albo id; nazwa nigdy nie staje się ścieżką wprost."""
    name = name.strip()
    if "\x00" in name:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    id_ = instructions.program_id(name)
    if not id_ and program_catalog.SKILL_NAME.match(name) and ".." not in name:
        id_ = name if (instructions.directory / name / "SKILL.md").is_file() else ""
    if not id_ or id_ in _hidden_instructions(instructions):
        similar = difflib.get_close_matches(
            program_catalog.commands_key(name), _visible_commands(instructions), n=5
        )
        raise ToolError(
            f"Nie ma instrukcji programu „{name}”."
            + (f" Podobne: {', '.join(similar)}." if similar else "")
            + " Nazwy programów podaje server_programs (otwarta dziedzina albo szukaj)."
        )
    directory = instructions.directory / id_
    # Katalog skilla będący dowiązaniem nie może prowadzić poza katalog skilli (także id z
    # indeks.json).
    if not directory.resolve().is_relative_to(instructions.directory.resolve()):
        raise ToolError(f"Nie ma instrukcji programu „{name}”.")
    return id_, directory


def _instructions_file(directory: Path, id_: str, file: str) -> Path:
    """Funkcja zwraca plik .md wewnątrz katalogu skilla — ścieżka jest znormalizowana, bez wyjścia
    poza katalog."""
    file = file.strip()
    if "\x00" in file:
        raise ToolError("Nazwa pliku instrukcji nie może zawierać znaku NUL.")
    if not file or file == "SKILL.md":
        path = directory / "SKILL.md"
    else:
        parts = file.split("/")
        if "\\" in file or file.startswith("/") or any(part in ("", ".", "..") for part in parts):
            raise ToolError(
                "Plik instrukcji podaj ścieżką względną z listy `dodatkowe`, np. "
                "references/opcje.md."
            )
        if not file.lower().endswith(".md"):
            raise ToolError(
                "Instrukcja udostępnia tylko pliki .md — skrypty uruchamiasz przez run_program."
            )
        path = directory / file
        if len(parts) == 1 and not path.is_file():
            path = directory / "references" / file
    root = directory.resolve()
    real = path.resolve()
    if not real.is_relative_to(root) or not real.is_file() or real.suffix.lower() != ".md":
        raise ToolError(
            f"Nie ma pliku {file} w instrukcji {id_} — dostępne pliki podaje pole `dodatkowe`."
        )
    return real


def _skill_files(directory: Path, pattern: str) -> list[str]:
    """Funkcja zwraca pliki skilla (ścieżki względne) bez ukrytych i bez próbek autora, najwyżej
    ``MAX_DODATKOWYCH``."""
    root = directory.resolve()
    files = []
    for path in sorted(directory.rglob(pattern)):
        relative = path.relative_to(directory)
        if any(part.startswith(".") or part in SKIPPED_IN_SKILL for part in relative.parts):
            continue
        if not path.resolve().is_relative_to(root):
            continue
        if path.is_file() and relative.as_posix() != "SKILL.md":
            files.append(relative.as_posix())
    return files[:MAX_EXTRA]


#: Pola rejestru, które opis programu podaje obok opisu szczegółowego (sposób wywołania).
CALL_FIELDS = ("wywolanie", "wejscie", "wyjscie", "zaleznosci", "aliasy")


def _program_entry(name: str) -> dict[str, Any] | None:
    """Wpis programu z wykazów agenta po nazwie, aliasie albo zapisie nazwy
    (``klucz_polecenia``)."""
    programs = program_catalog.agent_programs()
    if name in programs:
        return programs[name]
    key = program_catalog.commands_key(name)
    return next((w for n, w in programs.items() if program_catalog.commands_key(n) == key), None)


def _detailed_description(entry: dict[str, Any]) -> str:
    """Opis szczegółowy z rejestru; wpis bez niego (stary rejestr) składa go z pól opisu."""
    if entry.get("opis_szczegolowy"):
        return str(entry["opis_szczegolowy"])
    parts = [f"Do czego: {entry.get('do_czego') or program_catalog.short_description(entry)}"]
    if entry.get("kiedy_uzywac"):
        parts.append("Kiedy używać: " + "; ".join(map(str, entry["kiedy_uzywac"])))
    if entry.get("kiedy_NIE_uzywac"):
        parts.append(f"Kiedy nie używać: {entry['kiedy_NIE_uzywac']}")
    return "\n".join(parts)


def _find_skill(
    instructions: Any, name: str, entry: dict[str, Any] | None
) -> tuple[str, Path] | None:
    """Katalog instrukcji programu: po nazwie albo po instrukcji wskazanej w rejestrze."""
    if instructions is None:
        return None
    candidates = [name] + (
        [str(entry["skill"])] if entry is not None and entry.get("skill") else []
    )
    for candidate in candidates:
        try:
            return _instructions_directory(instructions, candidate)
        except ToolError:
            if entry is None:
                raise
    return None


@registry.register(
    "program_instrukcja",
    """Opis programu serwera: opis szczegółowy (do czego, kiedy używać, wywołanie z przykładem,
pułapki) i pełna instrukcja (przepisy krok po kroku, ustawienia jakości, sprawdzanie wyniku).
Obowiązkowo przed pierwszym użyciem programu w zadaniu — run_program odrzuca program, którego opisu
w tym zadaniu nie pobrano. Podaj nazwę programu z dziedziny. Pole `dodatkowe` wymienia dłuższe
materiały (references/…), które czytasz polem `file`; skrypty pomocnicze z pola `skrypty` uruchamiasz
przez run_program pełną ścieżką.""",
    InstructionsInput,
)
def program_instrukcja(ctx: ToolContext, args: InstructionsInput) -> ToolResult:
    name = args.name.strip()
    if "\x00" in name:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    entry = _program_entry(name)
    instructions = program_catalog.skills()
    if instructions is None and entry is None:
        raise ToolError(
            "Instrukcji programów nie ma jeszcze na tym serwerze, a programu „"
            + name
            + "” nie ma w katalogu. Nazwy programów podaje server_programs."
        )
    skill = _find_skill(instructions, name, entry)
    data: dict[str, Any] = {}
    if entry is not None and not args.file.strip():
        data = {
            "program": entry["polecenie"],
            "dziedzina": entry["dzial"],
            "opis_szczegolowy": _detailed_description(entry),
            **{field: entry[field] for field in CALL_FIELDS if entry.get(field)},
        }
        if ctx is not None:
            mark_described(ctx.run_id, entry["polecenie"])
    elif entry is None:
        data["uwaga"] = "To instrukcja wspólna kilku programów. Opis programu, którego chcesz \
użyć, pobierz \
po jego nazwie — run_program wymaga go przed pierwszym użyciem programu w zadaniu."
    if skill is None:
        if entry is None:
            raise ToolError(f"Nie ma instrukcji programu „{name}”.")
        data["instrukcja"] = ""
        return ToolResult(data, f"Opis programu {entry['polecenie']}")
    id_, directory = skill
    zone = machine_catalog.instructions_zone(id_)
    if zone and ctx is not None and not args.file.strip():
        from nexus_agent.tools import environment_input

        environment_input.mark_known(ctx.run_id, zone)
    path = _instructions_file(directory, id_, args.file)
    content = path.read_text(encoding="utf-8", errors="replace")
    file = path.relative_to(directory.resolve()).as_posix()
    data.update(
        {
            "instrukcja": id_,
            "plik": file,
            "znakow": len(content),
            "tresc": content[args.od : args.od + MAX_INSTRUCTIONS],
            "dodatkowe": _skill_files(directory, "*.md"),
            "skrypty": [f"{directory}/{name}" for name in _skill_files(directory, "scripts/*")],
        }
    )
    if args.od + MAX_INSTRUCTIONS < len(content):
        data["ucieto"] = f"dalszy ciąg: program_instrukcja z polem `od` = {args.od + MAX_INSTRUCTIONS}"
    title = f"Opis programu {entry['polecenie']}" if entry is not None else f"Instrukcja {id_}"
    return ToolResult(data, f"{title}: {file}")


#: Programy, których opis agent pobrał w danym zadaniu: identyfikator przebiegu — nazwy z rejestru.
#: Serwer narzędzi to jeden proces na zadanie (``nexus.mcp_server``), więc pamięć procesu wystarcza,
#: a klucz przebiegu oddziela zadania także wtedy, gdy proces obsłużyłby ich kilka.
_DESCRIBED: dict[uuid.UUID, set[str]] = {}


_DESCRIBED_LOCK = threading.Lock()


def mark_described(run_id: uuid.UUID, command: str) -> None:
    with _DESCRIBED_LOCK:
        _DESCRIBED.setdefault(run_id, set()).add(command)


def described(run_id: uuid.UUID) -> frozenset[str]:
    with _DESCRIBED_LOCK:
        return frozenset(_DESCRIBED.get(run_id, ()))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
