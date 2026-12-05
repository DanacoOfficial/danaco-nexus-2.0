// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { components } from "./generated/schema.ts";

type Schemas = components["schemas"];

export type Problem = Schemas["Problem"];
export type Tier = Schemas["Tier"];
export type Period = Schemas["Period"];
export type Catalog = Schemas["Catalog"];
export type CatalogPlan = Schemas["CatalogPlan"];
export type Subscription = Schemas["Subscription"];
export type SubscriptionState = Schemas["SubscriptionState"];
export type CheckoutRequest = Schemas["CheckoutRequest"];
export type CheckoutResponse = Schemas["CheckoutResponse"];
export type CheckoutSyncResponse = Schemas["CheckoutSyncResponse"];
export type PlanChangePreviewRequest = Schemas["PlanChangePreviewRequest"];
export type PlanChangePreview = Schemas["PlanChangePreview"];
export type PlanChangeRequest = Schemas["PlanChangeRequest"];
export type PortalSessionRequest = Schemas["PortalSessionRequest"];
export type UrlResponse = Schemas["UrlResponse"];
export type Coupon = Schemas["Coupon"];
export type Invoice = Schemas["Invoice"];
export type InvoiceList = Schemas["InvoiceList"];
export type Transaction = Schemas["Transaction"];
export type TransactionKind = Schemas["TransactionKind"];
export type TransactionList = Schemas["TransactionList"];
export type Credits = Schemas["Credits"];
export type CreditLedger = Schemas["CreditLedger"];
export type CreditLedgerEntry = Schemas["CreditLedgerEntry"];
export type TopUpRequest = Schemas["TopUpRequest"];
export type PaymentMethod = Schemas["PaymentMethod"];
export type PaymentMethodList = Schemas["PaymentMethodList"];
export type WalletSummary = Schemas["WalletSummary"];
export type FunnelSourceRequest = Schemas["FunnelSourceRequest"];

export interface PageQuery {
  cursor?: string;
  limit?: number;
}

export interface InvoiceListQuery extends PageQuery {
  refresh?: boolean;
}

export interface TransactionListQuery extends PageQuery {
  kind?: TransactionKind;
  from?: string;
  to?: string;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
