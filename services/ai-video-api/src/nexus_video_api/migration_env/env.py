# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-video-api/src/nexus_video_api/migration_env/env.py
# Responsibility:   Implements env.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Środowisko Alembic schematu media bazy nexus_video: tabela wersji leży w schemacie media."""

import os

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema

SCHEMAS = ("media", "app")
VERSION_SCHEMA = "media"
DATABASE_URL_VARIABLE = "DANACO_NEXUS_2_VIDEO_DATABASE_URL"


def database_url() -> str:
    url = context.config.get_main_option("sqlalchemy.url") or os.environ.get(DATABASE_URL_VARIABLE)
    if not url:
        raise RuntimeError(f"Brak adresu bazy: ustaw zmienną {DATABASE_URL_VARIABLE}.")
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=VERSION_SCHEMA,
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url())
    with engine.connect() as connection:
        for schema in SCHEMAS:
            connection.execute(CreateSchema(schema, if_not_exists=True))
        connection.commit()
        context.configure(
            connection=connection,
            version_table_schema=VERSION_SCHEMA,
            include_schemas=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
