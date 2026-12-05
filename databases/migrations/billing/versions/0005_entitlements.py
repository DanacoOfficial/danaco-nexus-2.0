# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele uprawnień: katalog cech, migawki, nadpisania, projekcje kont i organizacji, limity i liczniki."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

STATEMENTS = (
    """
    CREATE TABLE entitlement_features (
      key           text PRIMARY KEY,
      service       text NOT NULL,
      kind          text NOT NULL CHECK (kind IN ('access', 'quota', 'rate', 'metered')),
      unit          text,
      premium_only  boolean NOT NULL DEFAULT false,
      description   text NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE account_projection (
      account_sub         uuid PRIMARY KEY,
      kind                text NOT NULL CHECK (kind IN ('regular', 'trial', 'operator')),
      status              text NOT NULL,
      email_verified      boolean NOT NULL DEFAULT false,
      created_at          timestamptz NOT NULL DEFAULT now(),
      deletion_started_at timestamptz,
      source_event_id     uuid,
      updated_at          timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE org_roles (
      org_id           uuid NOT NULL,
      member_sub       uuid NOT NULL UNIQUE,
      role             text NOT NULL CHECK (role IN ('owner', 'admin', 'member')),
      source_event_id  uuid,
      updated_at       timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (org_id, member_sub)
    )
    """,
    """
    CREATE TABLE subject_entitlements (
      sub          uuid PRIMARY KEY,
      plan         text NOT NULL CHECK (plan IN ('free', 'standard', 'premium')),
      active       boolean NOT NULL,
      tier_code    text NOT NULL REFERENCES plans (code),
      org_id       uuid,
      state        text NOT NULL CHECK (state IN (
                     'trial_account', 'unverified', 'free', 'plan_active',
                     'plan_canceling', 'plan_grace', 'disabled')),
      paid_state   text NOT NULL DEFAULT 'none' CHECK (paid_state IN ('none', 'active', 'grace')),
      source       text NOT NULL DEFAULT 'own' CHECK (source IN ('own', 'override')),
      version      bigint NOT NULL DEFAULT 1,
      limits       jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(limits) = 'object'),
      computed_at  timestamptz NOT NULL DEFAULT now(),
      CHECK (plan <> 'premium' OR active)
    )
    """,
    """
    CREATE TABLE entitlement_overrides (
      sub          uuid NOT NULL,
      feature_key  text NOT NULL REFERENCES entitlement_features (key),
      value        jsonb NOT NULL,
      reason       text NOT NULL,
      set_by       text NOT NULL,
      expires_at   timestamptz,
      created_at   timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (sub, feature_key)
    )
    """,
    """
    CREATE TABLE limit_reservations (
      id               uuid PRIMARY KEY,
      sub              uuid NOT NULL,
      metric           text NOT NULL,
      amount           numeric NOT NULL CHECK (amount > 0),
      state            text NOT NULL CHECK (state IN ('held', 'committed', 'released', 'expired')),
      idempotency_key  uuid NOT NULL,
      expires_at       timestamptz,
      created_at       timestamptz NOT NULL DEFAULT now(),
      UNIQUE (sub, idempotency_key)
    )
    """,
    """
    CREATE TABLE usage_counters (
      sub             uuid NOT NULL,
      metric          text NOT NULL,
      component       text NOT NULL DEFAULT '',
      period_start    timestamptz NOT NULL,
      org_id          uuid,
      value           numeric NOT NULL DEFAULT 0,
      period_end      timestamptz,
      measured_at     timestamptz NOT NULL,
      source_service  text NOT NULL,
      updated_at      timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (sub, metric, component, period_start)
    )
    """,
    """
    CREATE INDEX limit_reservations_active ON limit_reservations (sub, metric)
    WHERE state IN ('held', 'committed')
    """,
    "CREATE INDEX limit_reservations_expiry ON limit_reservations (expires_at) WHERE state = 'held'",
    "CREATE INDEX subject_entitlements_org ON subject_entitlements (org_id) WHERE org_id IS NOT NULL",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
