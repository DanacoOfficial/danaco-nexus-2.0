# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/migrate.py
# Responsibility:   Implements migrate.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `nexus-builder-migrate`: uruchamianie migracji schematu `builder` (rola migratora)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from alembic import command
from alembic.config import Config
from nexus_builder_domain.settings import SettingsError, read_secret, required_variable

ENV_DIRECTORY = Path(__file__).with_name("migration_env")
CONFIGURATION_ERROR_EXIT_CODE = 78


def normalize_url(url: str) -> str:
    """Funkcja zamienia adres `postgresql://` na adres sterownika psycopg 3 używanego przez
    SQLAlchemy."""
    return (
        url.replace("postgresql://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://")
        else url
    )


def build_config(database_url: str, versions: Path) -> Config:
    config = Config(stdout=sys.stdout)
    config.set_main_option("script_location", str(ENV_DIRECTORY))
    config.set_main_option("path_separator", "os")
    config.set_main_option("version_locations", str(versions))
    config.set_main_option("file_template", "%%(rev)s_%%(slug)s")
    config.attributes["database_url"] = normalize_url(database_url)
    return config


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-builder-migrate")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("upgrade", help="stosuje migracje do rewizji").add_argument(
        "revision", nargs="?", default="head"
    )
    commands.add_parser("downgrade", help="cofa migracje do rewizji").add_argument("revision")
    commands.add_parser("current", help="pokazuje bieżącą rewizję bazy")
    commands.add_parser("heads", help="pokazuje najnowsze rewizje w katalogu migracji")
    return parser


def _configuration() -> tuple[str, Path]:
    url = read_secret("DANACO_NEXUS_2_BUILDER_MIGRATOR_DATABASE_URL", "migrator-database-url")
    versions = Path(required_variable("DANACO_NEXUS_2_BUILDER_MIGRATIONS_PATH"))
    if not url:
        raise SettingsError("Brak adresu bazy roli migratora (DANACO_NEXUS_2_BUILDER_MIGRATOR_DATABASE_URL).")
    return url, versions


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        config = build_config(*_configuration())
    except SettingsError as error:
        sys.stderr.write(f"Błąd konfiguracji: {error}\n")
        return CONFIGURATION_ERROR_EXIT_CODE
    match arguments.command:
        case "upgrade":
            command.upgrade(config, arguments.revision)
        case "downgrade":
            command.downgrade(config, arguments.revision)
        case "current":
            command.current(config)
        case "heads":
            command.heads(config)
    return 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
