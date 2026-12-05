// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/testing/fake-data.ts
// Responsibility:   Implements fake-data.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type {
  Catalog,
  Coupon,
  CreditLedger,
  Credits,
  Invoice,
  PaymentMethodList,
  Subscription,
  Transaction,
  WalletSummary,
} from "../types.ts";

export const FAKE_INVOICE: Invoice = {
  id: "in_0001",
  number: "FV/2026/10/0001",
  status: "paid",
  amount_minor: 4900,
  currency: "pln",
  created_at: "2026-10-01T08:00:00Z",
  hosted_url: "https://billing.example/invoices/in_0001",
  pdf_url: "https://billing.example/invoices/in_0001.pdf",
};

export const FAKE_TRANSACTION: Transaction = {
  id: "tx_0001",
  kind: "subscription_payment",
  amount_minor: 4900,
  currency: "pln",
  occurred_at: "2026-10-01T08:00:00Z",
  invoice_id: "in_0001",
};

export const FAKE_CATALOG: Catalog = {
  currency: "pln",
  vat_rate: 0.23,
  top_up_amounts_minor: [2500, 5000, 10000],
  plans: [
    { tier: "free", name: "Nexus Free", purchasable: false, month: null, year: null },
    {
      tier: "premium",
      name: "Personal Premium",
      purchasable: true,
      month: { net_minor: 3984, gross_minor: 4900 },
      year: { net_minor: 39837, gross_minor: 49000 },
    },
  ],
};

export const FAKE_SUBSCRIPTION: Subscription = {
  tier: "premium",
  period: "month",
  status: "active",
  state: {
    code: "active",
    title: "Plan aktywny",
    message: "Subskrypcja odnowi się automatycznie.",
    action: null,
  },
  current_period_end: "2026-11-01T08:00:00Z",
  cancel_at_period_end: false,
  invoice_due: null,
  upgrade_tier: null,
};

export const FAKE_CREDITS: Credits = {
  available: true,
  usage_share: 0.25,
  period_end: "2026-11-01T08:00:00Z",
  exhausted: false,
};

export const FAKE_LEDGER: CreditLedger = {
  items: [
    {
      occurred_at: "2026-10-02T10:00:00Z",
      service: "agent",
      description: "Przebieg agenta",
      usage_share: 0.02,
    },
  ],
  next_cursor: null,
};

export const FAKE_PAYMENT_METHODS: PaymentMethodList = {
  items: [{ brand: "visa", last4: "4242", exp_month: 12, exp_year: 2030, default: true }],
};

export const FAKE_COUPON: Coupon = { code: "WITAJ10", percent_off: 10, duration: "once" };

export const FAKE_WALLET_SUMMARY: WalletSummary = {
  plan: {
    tier: "premium",
    name: "Personal Premium",
    period: "month",
    status: "active",
    current_period_end: "2026-11-01T08:00:00Z",
    cancel_at_period_end: false,
  },
  next_payment: { amount_minor: 4900, currency: "pln", date: "2026-11-01T08:00:00Z" },
  credits: {
    available: true,
    usage_share: 0.25,
    exhausted: false,
    period_end: "2026-11-01T08:00:00Z",
  },
  payment_method: { brand: "visa", last4: "4242", exp_month: 12, exp_year: 2030 },
  invoice_due: null,
  organization: null,
  manage_url: "https://home.example/billing",
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
