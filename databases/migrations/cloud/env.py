# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Środowisko Alembic: połączenie rolą migracyjną z zmiennych `PG*` jednostki migracji."""

from alembic import context
from sqlalchemy import create_engine

VERSION_TABLE_SCHEMA = "app"


def run_migrations() -> None:
    engine = create_engine("postgresql+psycopg://")
    with engine.connect() as connection:
        context.configure(connection=connection, version_table_schema=VERSION_TABLE_SCHEMA)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
