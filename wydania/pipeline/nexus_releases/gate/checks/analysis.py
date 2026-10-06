"""Kontrole 7 i 15: analiza statyczna bezpieczeństwa (semgrep) i przepływy CI."""

from __future__ import annotations

import os

from ..context import Context
from ..registry import check
from ..result import Outcome
from .commands import Command, execute

BASE_CONFIGS = ("p/ci", "p/owasp-top-ten")
LANGUAGE_CONFIGS = {
    "python": "p/python",
    "node": "p/typescript",
    "go": "p/golang",
    "rust": "p/rust",
}
CONFIG_VARIABLE = "NEXUS_SEMGREP_CONFIGS"
WORKFLOWS_DIRECTORY = ".github/workflows"


def _semgrep_configs(context: Context) -> list[str]:
    """Rejestr z sieci; `NEXUS_SEMGREP_CONFIGS` (lista po przecinku) wskazuje reguły lokalne."""
    requested = os.environ.get(CONFIG_VARIABLE)
    if requested:
        return [entry for entry in requested.split(",") if entry]
    language_configs = [
        LANGUAGE_CONFIGS[p] for p in sorted(context.profiles) if p in LANGUAGE_CONFIGS
    ]
    return [*BASE_CONFIGS, *language_configs]


@check(7, "Analiza statyczna bezpieczeństwa")
def semgrep(context: Context) -> Outcome:
    arguments = ["semgrep", "scan", "--severity", "ERROR", "--metrics", "off", "--error"]
    arguments += ["--quiet", "--disable-version-check", "--jobs", "4"]
    for config in _semgrep_configs(context):
        arguments += ["--config", config]
    return execute(context, "semgrep", [Command([*arguments, "."])])


def _workflows(context: Context) -> list[str]:
    directory = context.directory / WORKFLOWS_DIRECTORY
    if not directory.is_dir():
        return []
    return sorted(
        context.relative(file)
        for file in context.tracked(f"{WORKFLOWS_DIRECTORY}/*")
        if file.suffix in (".yml", ".yaml")
    )


@check(15, "Przepływy CI")
def ci_workflows(context: Context) -> Outcome:
    files = _workflows(context)
    if not files:
        return Outcome.green("actionlint, zizmor", workflows=0)
    # składnik w podkatalogu repozytorium: actionlint szuka konfiguracji w korzeniu gita, więc wskazujemy ją wprost
    config = context.directory / ".github" / "actionlint.yaml"
    options = ["-config-file", ".github/actionlint.yaml"] if config.is_file() else []
    commands = [
        Command(["actionlint", *options, *files]),
        Command(["zizmor", "--offline", "--persona", "pedantic", WORKFLOWS_DIRECTORY]),
    ]
    return execute(context, "actionlint, zizmor", commands, workflows=len(files))
