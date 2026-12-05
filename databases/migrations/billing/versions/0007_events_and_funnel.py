# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Odbiorca zdarzeń (processed_events), tabela wychodząca (event_outbox) i tabele lejka."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

STATEMENTS = (
    """
    CREATE TABLE processed_events (
      group_name    text NOT NULL,
      event_id      uuid NOT NULL,
      processed_at  timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (group_name, event_id)
    )
    """,
    """
    CREATE TABLE event_outbox (
      id            uuid PRIMARY KEY,
      stream        text NOT NULL,
      envelope      jsonb NOT NULL,
      attempts      integer NOT NULL DEFAULT 0,
      last_error    text,
      created_at    timestamptz NOT NULL DEFAULT now(),
      published_at  timestamptz
    )
    """,
    """
    CREATE TABLE funnel_test_accounts (
      account_sub  uuid PRIMARY KEY,
      reason       varchar(40) NOT NULL DEFAULT '',
      marked_at    timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE funnel_entry_sources (
      account_sub      uuid PRIMARY KEY,
      utm_source       varchar(100) NOT NULL DEFAULT '',
      utm_medium       varchar(100) NOT NULL DEFAULT '',
      utm_campaign     varchar(100) NOT NULL DEFAULT '',
      utm_content      varchar(100) NOT NULL DEFAULT '',
      utm_term         varchar(100) NOT NULL DEFAULT '',
      entry_page       varchar(200) NOT NULL DEFAULT '',
      referrer_domain  varchar(253) NOT NULL DEFAULT '',
      cta              varchar(60) NOT NULL DEFAULT '',
      saved_at         timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE funnel_events (
      id            uuid PRIMARY KEY,
      account_sub   uuid NOT NULL,
      kind          text NOT NULL CHECK (kind IN ('bus', 'internal')),
      type          varchar(80) NOT NULL,
      time          timestamptz NOT NULL,
      source        varchar(60) NOT NULL,
      extension_id  varchar(80),
      from_ref      varchar(120),
      plan          varchar(10),
      tier          varchar(40),
      amount_minor  bigint,
      currency      char(3),
      request_id    uuid
    )
    """,
    """
    CREATE TABLE margin_parameters (
      name        varchar(40) PRIMARY KEY,
      value       varchar(40) NOT NULL,
      changed_at  timestamptz NOT NULL DEFAULT now()
    )
    """,
    "CREATE INDEX event_outbox_pending ON event_outbox (created_at) WHERE published_at IS NULL",
    "CREATE INDEX funnel_events_account ON funnel_events (account_sub, type, time)",
    "CREATE INDEX funnel_events_type ON funnel_events (type, time)",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
