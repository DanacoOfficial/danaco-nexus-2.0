# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/test_models_match_migrations.py
# Responsibility:   Implements test_models_match_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Modele SQLAlchemy opisują dokładnie ten schemat, który tworzą migracje."""

from __future__ import annotations

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from nexus_media.models import Base
from sqlalchemy.engine import Engine


def _is_version_table(name: str | None) -> bool:
    return name == "alembic_version"


def test_models_and_migrations_describe_the_same_schema(migrated: Engine) -> None:
    def include_object(_object: object, name: str | None, type_: str, *_: object) -> bool:
        return not (type_ == "table" and _is_version_table(name))

    with migrated.connect() as connection:
        context = MigrationContext.configure(
            connection,
            opts={
                "include_schemas": True,
                "include_object": include_object,
                "compare_type": True,
                "compare_server_default": True,
            },
        )
        differences = compare_metadata(context, Base.metadata)
    assert differences == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
