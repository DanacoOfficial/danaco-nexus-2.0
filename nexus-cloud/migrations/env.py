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
