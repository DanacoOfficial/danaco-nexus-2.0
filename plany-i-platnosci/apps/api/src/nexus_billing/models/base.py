"""Wspólna baza modeli deklaratywnych; metadane porównuje `alembic check`."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
