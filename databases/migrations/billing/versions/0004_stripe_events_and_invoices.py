# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Dziennik zdarzeń Stripe, faktury i noty korygujące."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

STRIPE_EVENTS = """
CREATE TABLE stripe_events (
  id               text PRIMARY KEY,
  type             text NOT NULL,
  livemode         boolean NOT NULL,
  source           text NOT NULL DEFAULT 'webhook' CHECK (source IN ('webhook', 'poll', 'import')),
  status           text NOT NULL
                   CHECK (status IN ('received', 'processing', 'processed', 'skipped', 'failed', 'abandoned')),
  skip_reason      text,
  error            text,
  payload          jsonb NOT NULL DEFAULT '{}'::jsonb,
  attempts         integer NOT NULL DEFAULT 0,
  next_attempt_at  timestamptz NOT NULL DEFAULT now(),
  created          timestamptz NOT NULL,
  taken_at         timestamptz,
  received_at      timestamptz NOT NULL DEFAULT now(),
  processed_at     timestamptz,
  state_before     jsonb
)
"""

INVOICES = """
CREATE TABLE invoices (
  id                  uuid PRIMARY KEY,
  stripe_invoice_id   text NOT NULL UNIQUE,
  account_sub         uuid NOT NULL,
  kind                text NOT NULL CHECK (kind IN ('subscription', 'top_up')),
  number              text,
  amount_total_minor  bigint NOT NULL,
  tax_minor           bigint NOT NULL DEFAULT 0,
  currency            text NOT NULL,
  status              text NOT NULL
                      CHECK (status IN ('draft', 'open', 'paid', 'void', 'uncollectible')),
  hosted_url          text,
  ksef_number         text,
  ksef_status         text CHECK (ksef_status IN ('pending', 'accepted', 'rejected')),
  issued_at           timestamptz,
  paid_at             timestamptz,
  created_at          timestamptz NOT NULL DEFAULT now()
)
"""

CREDIT_NOTES = """
CREATE TABLE credit_notes (
  id                     uuid PRIMARY KEY,
  stripe_credit_note_id  text NOT NULL UNIQUE,
  invoice_id             uuid NOT NULL REFERENCES invoices (id),
  account_sub            uuid NOT NULL,
  number                 text NOT NULL,
  amount_minor           bigint NOT NULL,
  tax_minor              bigint NOT NULL DEFAULT 0,
  refund_minor           bigint NOT NULL DEFAULT 0,
  currency               text NOT NULL,
  reason                 text,
  status                 text NOT NULL CHECK (status IN ('issued', 'void')),
  issued_at              timestamptz NOT NULL
)
"""

INDEXES = (
    "CREATE INDEX stripe_events_queue ON stripe_events (status, taken_at)",
    "CREATE INDEX stripe_events_type ON stripe_events (type)",
    "CREATE INDEX invoices_account ON invoices (account_sub, issued_at DESC)",
    "CREATE INDEX credit_notes_account ON credit_notes (account_sub, issued_at DESC)",
)


def upgrade() -> None:
    for statement in (STRIPE_EVENTS, INVOICES, CREDIT_NOTES, *INDEXES):
        op.execute(statement)
