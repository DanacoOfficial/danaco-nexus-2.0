"""Środowisko podprocesu bez konfiguracji usługi, ale z ustawieniami pomiaru pokrycia."""

import os


def minimal_process_environment() -> dict[str, str]:
    keep = ("PATH", "COVERAGE_PROCESS_START", "COVERAGE_RCFILE", "COVERAGE_CORE")
    return {name: os.environ[name] for name in keep if name in os.environ}
