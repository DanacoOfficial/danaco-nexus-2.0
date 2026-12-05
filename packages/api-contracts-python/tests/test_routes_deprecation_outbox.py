# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_routes_deprecation_outbox.py
# Responsibility:   Implements test_routes_deprecation_outbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from datetime import UTC, datetime, timedelta

import pytest
from nexus_api_contracts import deprecation, internal_routes, outbox_migration
from nexus_api_contracts.problems import ProblemError


def test_internal_routes_are_recognised():
    assert internal_routes.is_internal_route("post", "/api/mail/v1/internal/sync")
    assert internal_routes.is_internal_route("GET", "/api/billing/v1/entitlements/{sub}")
    assert internal_routes.is_internal_route("post", "/oauth/introspect")
    assert not internal_routes.is_internal_route("get", "/api/mail/v1/messages")


def test_routes_without_clients_are_reported():
    spec = {
        "paths": {
            "/api/mail/v1/internal/a": {"post": {"x-nexus-clients": ["nexus-cloud"]}},
            "/api/mail/v1/internal/b": {"post": {}},
            "/api/mail/v1/internal/c": {"get": {"x-nexus-clients": []}},
            "/api/mail/v1/messages": {"get": {}},
        }
    }
    assert internal_routes.routes_without_clients(spec) == [
        "GET /api/mail/v1/internal/c",
        "POST /api/mail/v1/internal/b",
    ]
    assert internal_routes.clients_of(spec, "POST", "/api/mail/v1/internal/a") == ["nexus-cloud"]


@pytest.mark.parametrize("client", [None, "nexus-obcy"])
def test_client_outside_list_is_denied(client):
    with pytest.raises(ProblemError) as error:
        internal_routes.check_client_allowed(["nexus-cloud"], client)
    assert error.value.extensions["reason"] == "client_not_allowed"


def test_listed_client_is_allowed():
    internal_routes.check_client_allowed(["nexus-cloud"], "nexus-cloud")


def lifecycle(days, audience="browser"):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    return deprecation.VersionLifecycle(
        start, start + timedelta(days=days), "https://docs.example/v1", audience, "v2"
    )


def test_deprecation_headers_and_sunset():
    item = lifecycle(90)
    headers = deprecation.deprecation_headers(item)
    assert headers["Deprecation"] == f"@{int(item.deprecated_at.timestamp())}"
    assert headers["Sunset"].endswith("GMT")
    assert headers["Link"] == '<https://docs.example/v1>; rel="deprecation"'
    assert not deprecation.is_sunset(item, item.sunset_at - timedelta(seconds=1))
    assert deprecation.is_sunset(item, item.sunset_at)
    assert deprecation.sunset_error(item).extensions == {"successor": "v2"}


def test_minimum_periods_are_enforced():
    with pytest.raises(ValueError, match="krótszy"):
        lifecycle(89)
    with pytest.raises(ValueError, match="krótszy"):
        lifecycle(179, "native")
    lifecycle(180, "native")


def test_dates_without_timezone_are_rejected():
    naive = datetime.now(UTC).replace(tzinfo=None)
    with pytest.raises(ValueError, match="strefę"):
        deprecation.VersionLifecycle(
            naive, naive + timedelta(days=365), "https://docs.example", "internal"
        )


class RecordingOperations:
    def __init__(self):
        self.calls = []

    def create_table(self, name, *items, **kwargs):
        self.calls.append(("create_table", name, kwargs["schema"]))

    def create_index(self, name, table, columns, **kwargs):
        self.calls.append(("create_index", name, table))

    def drop_table(self, name, **kwargs):
        self.calls.append(("drop_table", name, kwargs["schema"]))

    def drop_index(self, name, **kwargs):
        self.calls.append(("drop_index", name, kwargs["table_name"]))


def test_outbox_migration_creates_and_drops_both_tables():
    operations = RecordingOperations()
    outbox_migration.upgrade(operations, schema="mail")
    outbox_migration.downgrade(operations, schema="mail")
    created = [c[1] for c in operations.calls if c[0] == "create_table"]
    dropped = [c[1] for c in operations.calls if c[0] == "drop_table"]
    assert created == ["event_outbox", "processed_events"]
    assert sorted(dropped) == sorted(created)


def test_outbox_migration_renders_postgresql_sql():
    import io

    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    buffer = io.StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql", opts={"as_sql": True, "output_buffer": buffer}
    )
    with Operations.context(context):
        from alembic import op

        outbox_migration.upgrade(op, schema="mail")
        outbox_migration.downgrade(op, schema="mail")
    sql = buffer.getvalue()
    assert "CREATE TABLE mail.event_outbox" in sql
    assert "envelope JSONB NOT NULL" in sql
    assert "WHERE published_at IS NULL" in sql
    assert "PRIMARY KEY (group_name, event_id)" in sql
    assert "DROP TABLE mail.processed_events" in sql

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
