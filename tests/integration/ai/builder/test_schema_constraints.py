# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_schema_constraints.py
# Responsibility:   Implements test_schema_constraints.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ograniczenia schematu builder: UNIQUE częściowe, CHECK, klucze obce i wyzwalacz domen."""

import uuid
from collections.abc import Iterator

import psycopg
import pytest
from builder_services import Cluster
from psycopg import errors

OWNER = str(uuid.uuid4())


def _new_site(connection: psycopg.Connection[tuple[object, ...]], address: str) -> str:
    row = connection.execute(
        "INSERT INTO builder.sites (user_id, address, title, kind) "
        "VALUES (%s, %s, 'Strona', 'site_static') RETURNING id",
        (OWNER, address),
    ).fetchone()
    assert row is not None
    return str(row[0])


def _new_version(connection: psycopg.Connection[tuple[object, ...]], site: str, number: int) -> str:
    row = connection.execute(
        "INSERT INTO builder.site_versions (site_id, number, created_by, file_count, total_size) "
        "VALUES (%s, %s, 'user', 0, 0) RETURNING id",
        (site, number),
    ).fetchone()
    assert row is not None
    return str(row[0])


def _deployment(
    connection: psycopg.Connection[tuple[object, ...]], site: str, version: str, status: str
) -> str:
    row = connection.execute(
        "INSERT INTO builder.deployments (site_id, version_id, status, created_by, user_id) "
        "VALUES (%s, %s, %s, 'user', %s) RETURNING id",
        (site, version, status, OWNER),
    ).fetchone()
    assert row is not None
    return str(row[0])


@pytest.fixture
def connection(schema_database: Cluster) -> Iterator[psycopg.Connection[tuple[object, ...]]]:
    with psycopg.connect(schema_database.conninfo) as opened:
        yield opened
        opened.rollback()


def test_only_one_active_deployment_per_site(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "jedna-aktywna")
    version = _new_version(connection, site, 1)
    _deployment(connection, site, version, "active")
    _deployment(connection, site, version, "superseded")
    with pytest.raises(errors.UniqueViolation):
        _deployment(connection, site, version, "active")


def test_domain_hostname_is_unique_until_removed(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "domeny")
    insert = (
        "INSERT INTO builder.domains (user_id, hostname, target_kind, site_id, "
        "verification_token, status, cert_status) "
        "VALUES (%s, 'example.pl', 'site', %s, 't', %s, 'none')"
    )
    connection.execute(insert, (OWNER, site, "removed"))
    connection.execute(insert, (OWNER, site, "active"))
    with pytest.raises(errors.UniqueViolation):
        connection.execute(insert, (OWNER, site, "pending_dns"))


def test_only_one_build_in_progress_per_site(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "budowy")
    version = _new_version(connection, site, 1)
    insert = (
        "INSERT INTO builder.builds (site_id, user_id, task_id, status, input_version_id) "
        "VALUES (%s, %s, gen_random_uuid(), %s, %s)"
    )
    connection.execute(insert, (site, OWNER, "succeeded", version))
    connection.execute(insert, (site, OWNER, "running", version))
    with pytest.raises(errors.UniqueViolation):
        connection.execute(insert, (site, OWNER, "starting", version))


def test_site_address_must_be_valid_subdomain(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    for address in ("-zly", "Zly", "zly-", "a" * 49):
        with pytest.raises(errors.CheckViolation):
            _new_site(connection, address)
        connection.rollback()


def test_deleting_site_removes_deployed_versions_and_dependents(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "do-usuniecia")
    version = _new_version(connection, site, 1)
    deployment = _deployment(connection, site, version, "active")
    connection.execute("UPDATE builder.sites SET active_deployment_id = %s", (deployment,))
    connection.execute("DELETE FROM builder.sites WHERE id = %s", (site,))
    connection.execute("SET CONSTRAINTS ALL IMMEDIATE")
    left = connection.execute("SELECT count(*) FROM builder.deployments").fetchone()
    assert left == (0,)


def test_deployed_version_cannot_be_deleted_alone(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "wersja-wdrozona")
    version = _new_version(connection, site, 1)
    _deployment(connection, site, version, "active")
    connection.execute("DELETE FROM builder.site_versions WHERE id = %s", (version,))
    with pytest.raises(errors.ForeignKeyViolation):
        connection.execute("SET CONSTRAINTS ALL IMMEDIATE")


def test_domain_fails_when_its_site_is_deleted(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    site = _new_site(connection, "domena-sieroca")
    connection.execute(
        "INSERT INTO builder.domains (user_id, hostname, target_kind, site_id, "
        "verification_token, status, cert_status) "
        "VALUES (%s, 'sierota.pl', 'site', %s, 't', 'active', 'issued')",
        (OWNER, site),
    )
    connection.execute("DELETE FROM builder.sites WHERE id = %s", (site,))
    row = connection.execute(
        "SELECT status, site_id FROM builder.domains WHERE hostname = 'sierota.pl'"
    ).fetchone()
    assert row == ("failed", None)


def test_domain_requires_exactly_one_target_matching_kind(
    connection: psycopg.Connection[tuple[object, ...]],
) -> None:
    with pytest.raises(errors.CheckViolation):
        connection.execute(
            "INSERT INTO builder.domains (user_id, hostname, target_kind, "
            "verification_token, status, cert_status) "
            "VALUES (%s, 'bez-celu.pl', 'site', 't', 'active', 'none')",
            (OWNER,),
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
