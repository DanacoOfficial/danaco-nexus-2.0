# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/base.py
# Responsibility:   Implements base.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Podstawa modeli schematu `media`: wspólne metadane, typy kolumn i wartości dopuszczalne."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, ClassVar

from sqlalchemy import MetaData, text
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import DeclarativeBase, mapped_column

MEDIA_SCHEMA = "media"
APP_SCHEMA = "app"
SERVICES = ("video", "audio")

UUID_DEFAULT = text("gen_random_uuid()")
NOW = text("now()")
EMPTY_OBJECT = text("'{}'::jsonb")
EMPTY_ARRAY = text("'[]'::jsonb")


class Base(DeclarativeBase):
    """Wspólna definicja tabel; każda usługa zawęża `kind` i `service` w swojej migracji."""

    metadata = MetaData(schema=MEDIA_SCHEMA)
    type_annotation_map: ClassVar[dict[Any, Any]] = {
        uuid.UUID: pg.UUID(as_uuid=True),
        datetime: pg.TIMESTAMP(timezone=True),
        dict[str, Any]: pg.JSONB,
    }


def quoted(values: tuple[str, ...]) -> str:
    """Funkcja zwraca listę wartości do ograniczenia CHECK ... IN (...)."""
    return ", ".join(f"'{value}'" for value in values)


def primary_uuid() -> Any:
    return mapped_column(pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True)


def created_at() -> Any:
    return mapped_column(pg.TIMESTAMP(timezone=True), server_default=NOW, nullable=False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
