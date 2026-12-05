// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createTransport } from "./transport.ts";
import type { BillingClientOptions, CallOptions, Transport } from "./transport.ts";
import type {
  Catalog,
  CheckoutRequest,
  CheckoutResponse,
  CheckoutSyncResponse,
  Coupon,
  CreditLedger,
  Credits,
  FunnelSourceRequest,
  Invoice,
  InvoiceList,
  InvoiceListQuery,
  PageQuery,
  PaymentMethodList,
  PlanChangePreview,
  PlanChangePreviewRequest,
  PlanChangeRequest,
  PortalSessionRequest,
  Subscription,
  TopUpRequest,
  TransactionList,
  TransactionListQuery,
  UrlResponse,
  WalletSummary,
} from "./types.ts";

const API = "/api/billing/v1";

type Call = CallOptions | undefined;

function subscriptionRoutes(call: Transport) {
  return {
    getCatalog: (c?: Call) =>
      call<Catalog>({ method: "GET", path: `${API}/catalog`, authenticated: false }, c),
    getSubscription: (c?: Call) =>
      call<Subscription>({ method: "GET", path: `${API}/subscription` }, c),
    createCheckoutSession: (body: CheckoutRequest, c?: Call) =>
      call<CheckoutResponse>(
        { method: "POST", path: `${API}/checkout-sessions`, body, idempotent: true },
        c,
      ),
    syncCheckoutSession: (sessionId: string, c?: Call) =>
      call<CheckoutSyncResponse>(
        {
          method: "POST",
          path: `${API}/checkout-sessions/${encodeURIComponent(sessionId)}/sync`,
          idempotent: true,
        },
        c,
      ),
    previewPlanChange: (body: PlanChangePreviewRequest, c?: Call) =>
      call<PlanChangePreview>(
        { method: "POST", path: `${API}/plan-changes/preview`, body, idempotent: true },
        c,
      ),
    changePlan: (body: PlanChangeRequest, c?: Call) =>
      call<Subscription>(
        { method: "POST", path: `${API}/plan-changes`, body, idempotent: true },
        c,
      ),
    createPortalSession: (body: PortalSessionRequest, c?: Call) =>
      call<UrlResponse>(
        { method: "POST", path: `${API}/portal-sessions`, body, idempotent: true },
        c,
      ),
    validateCoupon: (code: string, c?: Call) =>
      call<Coupon>(
        { method: "POST", path: `${API}/coupons/validate`, body: { code }, idempotent: true },
        c,
      ),
  };
}

function invoiceRoutes(call: Transport) {
  return {
    listInvoices: (query: InvoiceListQuery = {}, c?: Call) =>
      call<InvoiceList>(
        {
          method: "GET",
          path: `${API}/invoices`,
          query: {
            ...query,
            refresh: query.refresh === undefined ? undefined : Number(query.refresh),
          },
        },
        c,
      ),
    getInvoice: (invoiceId: string, c?: Call) =>
      call<Invoice>({ method: "GET", path: `${API}/invoices/${encodeURIComponent(invoiceId)}` }, c),
    listTransactions: (query: TransactionListQuery = {}, c?: Call) =>
      call<TransactionList>({ method: "GET", path: `${API}/transactions`, query }, c),
  };
}

function walletRoutes(call: Transport) {
  return {
    getCredits: (c?: Call) => call<Credits>({ method: "GET", path: `${API}/credits` }, c),
    listCreditLedger: (query: PageQuery = {}, c?: Call) =>
      call<CreditLedger>({ method: "GET", path: `${API}/credits/ledger`, query }, c),
    createTopUp: (body: TopUpRequest, c?: Call) =>
      call<UrlResponse>({ method: "POST", path: `${API}/top-ups`, body, idempotent: true }, c),
    listPaymentMethods: (c?: Call) =>
      call<PaymentMethodList>({ method: "GET", path: `${API}/payment-methods` }, c),
    getWalletSummary: (c?: Call) =>
      call<WalletSummary>({ method: "GET", path: `${API}/wallet/summary` }, c),
    recordFunnelSource: (body: FunnelSourceRequest, c?: Call) =>
      call<void>({ method: "POST", path: `${API}/funnel/source`, body, idempotent: true }, c),
  };
}

export function createBillingClient(options: BillingClientOptions) {
  const call = createTransport(options);
  return { ...subscriptionRoutes(call), ...invoiceRoutes(call), ...walletRoutes(call) };
}

export type BillingClient = ReturnType<typeof createBillingClient>;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
