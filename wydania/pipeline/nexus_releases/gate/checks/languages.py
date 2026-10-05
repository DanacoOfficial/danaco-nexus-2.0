"""Kontrole 11, 12 i 13: TypeScript, Go i Rust."""

from __future__ import annotations

from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version
from .commands import Command, execute, failure_description

LOCAL_TOOLS = "node_modules/.bin"


def _project_tool(context: Context, name: str) -> str:
    """Wersja z `node_modules` projektu (wtyczki ESLint i TypeScript 6), inaczej z serwera."""
    local = context.directory / LOCAL_TOOLS / name
    return str(local) if local.is_file() else name


def _file_directories(context: Context, name: str) -> list[Path]:
    return sorted(file.parent for file in context.tracked(f"*{name}") if file.name == name)


@check(11, "Lint i typy TypeScript", profiles={"node"})
def typescript(context: Context) -> Outcome:
    commands = [Command([_project_tool(context, "eslint"), ".", "--max-warnings", "0"])]
    for directory in _file_directories(context, "tsconfig.json"):
        arguments = [_project_tool(context, "tsc"), "--noEmit", "-p", "tsconfig.json"]
        commands.append(Command(arguments, directory))
    return execute(context, "eslint, tsc", commands, version_from="eslint")


def _go_notes(context: Context, directory: Path) -> list[str]:
    notes = []
    go_format = Command(["gofmt", "-l", "."], directory)
    result = run_command(go_format.arguments, directory, limit_s=go_format.limit_s)
    if result.code != 0 or result.output.strip():
        notes.append(failure_description(context, go_format, result))
    vet = Command(["go", "vet", "./..."], directory)
    result = run_command(vet.arguments, directory, limit_s=vet.limit_s)
    if result.code != 0:
        notes.append(failure_description(context, vet, result))
    return notes


@check(12, "Go", profiles={"go"})
def go(context: Context) -> Outcome:
    modules = _file_directories(context, "go.mod")
    notes = [note for directory in modules for note in _go_notes(context, directory)]
    version = tool_version("go", context.directory, "version")
    return Outcome.from_notes("gofmt, go vet", notes, version, modules=len(modules))


@check(13, "Rust", profiles={"rust"})
def rust(context: Context) -> Outcome:
    projects = (
        _file_directories(context, "Cargo.lock") or _file_directories(context, "Cargo.toml")[:1]
    )
    commands = []
    for directory in projects:
        commands.append(Command(["cargo", "fmt", "--check"], directory))
        commands.append(
            Command(["cargo", "clippy", "--all-targets", "--", "-D", "warnings"], directory)
        )
    return execute(
        context, "cargo fmt, cargo clippy", commands, version_from="cargo", projects=len(projects)
    )
