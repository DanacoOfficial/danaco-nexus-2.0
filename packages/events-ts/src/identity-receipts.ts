// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/identity-receipts.ts
// Responsibility:   Implements identity-receipts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Klient HTTP tras wewnętrznych `nexus-identity` dla potwierdzeń usunięcia i części eksportu. */
import { requireSafeUrl } from "@nexus/api-contracts";
import type { IdentityReceipts } from "./account-lifecycle.js";

export type TokenProvider = () => Promise<string>;
export const INTERNAL_PREFIX = "/api/identity/v1/internal";
export const TIMEOUT_MS = 10_000;

/** `nexus-identity` odrzucił potwierdzenie albo część eksportu. */
export class ReceiptRejectedError extends Error {}

export class HttpIdentityReceipts implements IdentityReceipts {
  private readonly baseUrl: string;

  constructor(
    baseUrl: string,
    private readonly token: TokenProvider,
    private readonly fetchImplementation: typeof fetch = fetch,
  ) {
    requireSafeUrl(baseUrl);
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  private async headers(extra: Record<string, string>): Promise<Record<string, string>> {
    return { Authorization: `Bearer ${await this.token()}`, ...extra };
  }

  async sendDeletionReceipt(
    subject: string,
    component: string,
    deletionId: string,
    result: string,
    counts: Record<string, number>,
  ): Promise<void> {
    const response = await this.fetchImplementation(
      `${this.baseUrl}${INTERNAL_PREFIX}/deletions/${subject}/receipts/${component}`,
      {
        method: "POST",
        body: JSON.stringify({ deletion_id: deletionId, result, counts }),
        headers: await this.headers({ "Content-Type": "application/json", "Idempotency-Key": deletionId }),
        signal: AbortSignal.timeout(TIMEOUT_MS),
      },
    );
    if (![200, 201, 204].includes(response.status)) {
      throw new ReceiptRejectedError(`potwierdzenie usunięcia: HTTP ${response.status}`);
    }
  }

  async sendExportPart(exportId: string, component: string, archive: Uint8Array, digest: string): Promise<void> {
    const response = await this.fetchImplementation(
      `${this.baseUrl}${INTERNAL_PREFIX}/exports/${exportId}/parts/${component}`,
      {
        method: "PUT",
        body: archive as BodyInit,
        headers: await this.headers({ "Content-Type": "application/zip", "Repr-Digest": digest }),
        signal: AbortSignal.timeout(TIMEOUT_MS),
      },
    );
    if (![200, 201].includes(response.status)) {
      throw new ReceiptRejectedError(`część eksportu: HTTP ${response.status}`);
    }
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
