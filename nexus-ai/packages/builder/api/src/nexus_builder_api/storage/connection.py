"""Typ połączenia PostgreSQL używany przez magazyn stron."""

from typing import Any

import psycopg

Connection = psycopg.Connection[tuple[Any, ...]]
