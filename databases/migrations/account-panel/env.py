# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import asyncio
import os

from alembic import context
from home_api.db import models  # noqa: F401  (rejestruje tabele w metadanych)
from home_api.db.base import Base
from home_api.notifications import models as notification_models  # noqa: F401
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL_VARIABLE = "DANACO_NEXUS_2_HOME_MIGRATOR_DATABASE_URL"

config = context.config
target_metadata = Base.metadata
MANAGED_SCHEMAS = {None, "notifications"}


def include_name(name: str | None, type_: str, _parent_names: object) -> bool:
    if type_ == "schema":
        return name in MANAGED_SCHEMAS
    return True


def database_url() -> str:
    configured = config.get_main_option("sqlalchemy.url") or os.environ.get(DATABASE_URL_VARIABLE)
    if not configured:
        raise RuntimeError(f"Brak adresu bazy: ustaw {DATABASE_URL_VARIABLE}.")
    return configured


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_on_connection(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_schemas=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(database_url())
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations_on_connection)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
