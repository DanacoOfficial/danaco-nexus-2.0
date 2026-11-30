# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Punkt wejścia polecenia `nexus-builder-hosting`."""

from nexus_builder_api.process import run
from nexus_builder_domain.settings import Role


def main() -> None:
    run(Role.HOSTING)
