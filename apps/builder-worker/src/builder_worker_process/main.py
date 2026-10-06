"""Punkt wejścia polecenia `nexus-builder-worker`."""

from nexus_builder_api.process import run
from nexus_builder_domain.settings import Role


def main() -> None:
    run(Role.WORKER)
