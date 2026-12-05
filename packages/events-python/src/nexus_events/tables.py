# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/tables.py
# Responsibility:   Implements tables.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabele szyny w schemacie `app` bazy składnika (DDL z `nexus_api_contracts.outbox_migration`)."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

SCHEMA = "app"
OUTBOX_CHANNEL = "event_outbox"

metadata = sa.MetaData(schema=SCHEMA)

event_outbox = sa.Table(
    "event_outbox",
    metadata,
    sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
    sa.Column("stream", sa.Text(), nullable=False),
    sa.Column("envelope", postgresql.JSONB(), nullable=False),
    sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("last_error", sa.Text()),
    sa.Column(
        "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
    sa.Column("published_at", sa.DateTime(timezone=True)),
)

processed_events = sa.Table(
    "processed_events",
    metadata,
    sa.Column("group_name", sa.Text(), nullable=False),
    sa.Column("event_id", postgresql.UUID(as_uuid=False), nullable=False),
    sa.Column(
        "processed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
    sa.PrimaryKeyConstraint("group_name", "event_id"),
)

account_lifecycle_runs = sa.Table(
    "account_lifecycle_runs",
    metadata,
    sa.Column("deletion_id", postgresql.UUID(as_uuid=False), primary_key=True),
    sa.Column("subject", postgresql.UUID(as_uuid=False), nullable=False),
    sa.Column("status", sa.Text(), nullable=False),
    sa.Column("counts", postgresql.JSONB(), nullable=False),
    sa.Column(
        "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
    sa.CheckConstraint(
        "status IN ('deleted', 'receipt_sent')", name="account_lifecycle_runs_status"
    ),
)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
