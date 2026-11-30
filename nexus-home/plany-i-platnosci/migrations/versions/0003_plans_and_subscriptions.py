# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele planów, klientów Stripe, subskrypcji, pozycji subskrypcji i kuponów (część płatności)."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

PLANS = """
CREATE TABLE plans (
  code                text PRIMARY KEY,
  name                text,
  credits_per_period  bigint CHECK (credits_per_period >= 0),
  price_month_minor   bigint CHECK (price_month_minor >= 0),
  price_year_minor    bigint CHECK (price_year_minor >= 0),
  vat_rate            numeric(5,2) NOT NULL DEFAULT 23,
  currency            text NOT NULL DEFAULT 'PLN',
  stripe_price_ids    jsonb NOT NULL DEFAULT '{}'::jsonb,
  sellable            boolean NOT NULL DEFAULT false,
  level               text NOT NULL CHECK (level IN ('free', 'standard', 'premium')),
  sort_order          integer NOT NULL,
  upgrade_to          text,
  limits              jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(limits) = 'object'),
  catalog_version     integer NOT NULL DEFAULT 0,
  updated_at          timestamptz NOT NULL DEFAULT now()
)
"""

STRIPE_CUSTOMERS = """
CREATE TABLE stripe_customers (
  account_sub         uuid PRIMARY KEY,
  stripe_customer_id  text UNIQUE,
  email_snapshot      text,
  legacy_reference    text,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  anonymized_at       timestamptz
)
"""

SUBSCRIPTIONS = """
CREATE TABLE subscriptions (
  id                      uuid PRIMARY KEY,
  account_sub             uuid NOT NULL UNIQUE,
  source                  text NOT NULL CHECK (source IN ('stripe', 'operator')),
  stripe_subscription_id  text UNIQUE,
  plan_code               text NOT NULL REFERENCES plans (code),
  period                  text CHECK (period IN ('month', 'year')),
  status                  text NOT NULL
                          CHECK (status IN ('none', 'active', 'past_due', 'canceled', 'incomplete')),
  current_period_start    timestamptz,
  current_period_end      timestamptz,
  cancel_at_period_end    boolean NOT NULL DEFAULT false,
  coupon_code             text,
  consents                jsonb NOT NULL DEFAULT '{}'::jsonb,
  last_event_at           timestamptz,
  created_at              timestamptz NOT NULL DEFAULT now(),
  updated_at              timestamptz NOT NULL DEFAULT now(),
  CHECK (source = 'operator' OR stripe_subscription_id IS NOT NULL OR status = 'none')
)
"""

SUBSCRIPTION_ITEMS = """
CREATE TABLE subscription_items (
  stripe_item_id   text PRIMARY KEY,
  subscription_id  uuid NOT NULL REFERENCES subscriptions (id) ON DELETE CASCADE,
  stripe_price_id  text NOT NULL,
  kind             text NOT NULL CHECK (kind IN ('plan')),
  quantity         integer NOT NULL DEFAULT 1 CHECK (quantity >= 1)
)
"""

COUPONS = """
CREATE TABLE coupons (
  id                    uuid PRIMARY KEY,
  code                  text NOT NULL UNIQUE,
  stripe_promotion_id   text,
  stripe_coupon_id      text,
  percent_off           numeric(5,2) CHECK (percent_off > 0 AND percent_off <= 100),
  amount_off_minor      bigint CHECK (amount_off_minor > 0),
  currency              text,
  description           text,
  active                boolean NOT NULL DEFAULT true,
  expires_at            timestamptz,
  checked_at            timestamptz
)
"""


def upgrade() -> None:
    for statement in (PLANS, STRIPE_CUSTOMERS, SUBSCRIPTIONS, SUBSCRIPTION_ITEMS, COUPONS):
        op.execute(statement)
    op.create_index("subscription_items_subscription", "subscription_items", ["subscription_id"])
