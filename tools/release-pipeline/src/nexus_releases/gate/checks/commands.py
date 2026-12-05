# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/commands.py
# Responsibility:   Implements commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólny sposób uruchamiania narzędzi kontroli: lista poleceń, jedna uwaga na niepowodzenie."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from ..context import Context
from ..result import Outcome
from ..run import CommandResult, run_command, tool_version

OUTPUT_TAIL = 400
LOCAL_TOOLS = "node_modules/.bin"


@dataclass(frozen=True)
class Command:
    arguments: Sequence[str]
    directory: Path | None = None
    limit_s: float = 600
    #: Pole zawiera kody wyjścia uznawane za sukces (na przykład 0 dla gofmt).
    allowed: tuple[int, ...] = (0,)


def project_tool(context: Context, name: str) -> str:
    """Program z `node_modules/.bin` projektu (widzi jego wtyczki), inaczej z serwera."""
    local = context.directory / LOCAL_TOOLS / name
    return str(local) if local.is_file() else name


def tail(output: str, length: int = OUTPUT_TAIL) -> str:
    return output.strip()[-length:]


def failure_description(context: Context, command: Command, result: CommandResult) -> str:
    directory = command.directory or context.directory
    location = context.relative(directory) or "."
    name = " ".join(command.arguments)
    return f"{name} w {location} (kod {result.code}): {tail(result.output)}"


def execute(
    context: Context,
    tool: str,
    commands: Sequence[Command],
    *,
    version_from: str | None = None,
    **counts: int | str | bool,
) -> Outcome:
    """Uruchamia polecenia po kolei; każde z kodem spoza `dozwolone` jest jedną uwagą."""
    notes = []
    for command in commands:
        directory = command.directory or context.directory
        result = run_command(command.arguments, directory, limit_s=command.limit_s)
        if result.code not in command.allowed:
            notes.append(failure_description(context, command, result))
    version = (
        tool_version(version_from or commands[0].arguments[0], context.directory)
        if commands
        else ""
    )
    return Outcome.from_notes(tool, notes, version, commands=len(commands), **counts)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
