# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_api/storage/sites.py
# Responsibility:   Implements sites.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wiersze stron (`builder.sites`): zakładanie, wyszukiwanie po adresie i blokada na czas zapisu."""

from __future__ import annotations

import uuid
from typing import NamedTuple

import psycopg.errors
from nexus_builder_domain.storage.errors import SiteError
from nexus_builder_domain.storage.paths import check_address

from nexus_builder_api.storage.connection import Connection

KINDS = ("site_static", "site_kit", "app_static")
MAX_TITLE_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 4000


class SiteRef(NamedTuple):
    id: uuid.UUID
    user_id: uuid.UUID
    address: str


def not_found(address: str) -> SiteError:
    return SiteError(f"Strona {address!r} nie istnieje.")


def create_site(
    connection: Connection,
    user_id: uuid.UUID,
    address: str,
    title: str,
    description: str = "",
    kind: str = "site_static",
    org_id: uuid.UUID | None = None,
) -> SiteRef:
    """Zakłada stronę; zajęty adres zgłasza `SiteError`."""
    address = check_address(address)
    if kind not in KINDS:
        raise SiteError(f"Nieznany rodzaj strony: {kind!r}.")
    title = title.strip()[:MAX_TITLE_LENGTH] or address
    try:
        with connection.transaction():
            (row,) = connection.execute(
                "INSERT INTO builder.sites (user_id, org_id, address, title, description, kind)"
                " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (
                    user_id,
                    org_id,
                    address,
                    title,
                    description.strip()[:MAX_DESCRIPTION_LENGTH],
                    kind,
                ),
            ).fetchall()
    except psycopg.errors.UniqueViolation:
        raise SiteError(f"Strona o adresie {address!r} już istnieje.") from None
    return SiteRef(id=row[0], user_id=user_id, address=address)


def find_site(connection: Connection, address: str) -> SiteRef:
    """Strona widoczna dla bieżącego podmiotu; cudza strona jest jak strona, której nie ma."""
    address = check_address(address)
    row = connection.execute(
        "SELECT id, user_id FROM builder.sites WHERE address = %s", (address,)
    ).fetchone()
    if row is None:
        raise not_found(address)
    return SiteRef(id=row[0], user_id=row[1], address=address)


def lock_site(connection: Connection, site: SiteRef) -> None:
    """Blokuje wiersz strony do końca transakcji: serializuje zapisy szkicu i wersji."""
    row = connection.execute(
        "SELECT 1 FROM builder.sites WHERE id = %s FOR UPDATE", (site.id,)
    ).fetchone()
    if row is None:
        raise not_found(site.address)


def touch_site(connection: Connection, site: SiteRef) -> None:
    connection.execute(
        "UPDATE builder.sites SET updated_at = clock_timestamp() WHERE id = %s", (site.id,)
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
