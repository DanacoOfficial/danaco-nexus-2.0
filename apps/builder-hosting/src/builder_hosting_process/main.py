"""Punkt wejścia polecenia `nexus-builder-hosting`."""

from nexus_builder_api.process import run
from nexus_builder_domain.settings import Role


def main() -> None:
    run(Role.HOSTING)
