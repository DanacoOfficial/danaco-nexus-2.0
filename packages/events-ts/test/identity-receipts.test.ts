// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/identity-receipts.test.ts
// Responsibility:   Implements identity-receipts.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { InsecureUrlError } from "@nexus/api-contracts";
import { HttpIdentityReceipts, ReceiptRejectedError } from "../src/identity-receipts.js";

const BASE = "http://127.0.0.1:9211";
const [SUB, DELETION, EXPORT] = ["sub-1", "del-1", "exp-1"];
const token = async (): Promise<string> => "token-uslugi";

function client(status: number): { receipts: HttpIdentityReceipts; seen: { url: string; init: RequestInit }[] } {
  const seen: { url: string; init: RequestInit }[] = [];
  const fakeFetch = (async (url: string, init: RequestInit) => {
    seen.push({ url, init });
    return new Response(null, { status });
  }) as unknown as typeof fetch;
  return { receipts: new HttpIdentityReceipts(BASE, token, fakeFetch), seen };
}

describe("klient potwierdzeń nexus-identity", () => {
  it("potwierdzenie usunięcia idzie trasą wewnętrzną z kluczem idempotencji", async () => {
    const { receipts, seen } = client(200);
    await receipts.sendDeletionReceipt(SUB, "cloud", DELETION, "deleted", { files: 2 });
    const [request] = seen;
    expect(request?.url).toBe(`${BASE}/api/identity/v1/internal/deletions/${SUB}/receipts/cloud`);
    expect(request?.init.method).toBe("POST");
    const headers = request?.init.headers as Record<string, string>;
    expect(headers["Idempotency-Key"]).toBe(DELETION);
    expect(headers["Authorization"]).toBe("Bearer token-uslugi");
    expect(JSON.parse(request?.init.body as string)).toEqual({
      deletion_id: DELETION,
      result: "deleted",
      counts: { files: 2 },
    });
  });

  it("część eksportu idzie jako zip z Repr-Digest", async () => {
    const { receipts, seen } = client(201);
    await receipts.sendExportPart(EXPORT, "cloud", Buffer.from("PK"), "sha-256=:abc=:");
    const [request] = seen;
    expect(request?.url).toBe(`${BASE}/api/identity/v1/internal/exports/${EXPORT}/parts/cloud`);
    expect(request?.init.method).toBe("PUT");
    const headers = request?.init.headers as Record<string, string>;
    expect(headers["Content-Type"]).toBe("application/zip");
    expect(headers["Repr-Digest"]).toBe("sha-256=:abc=:");
    expect(Buffer.from(request?.init.body as Uint8Array).toString()).toBe("PK");
  });

  it("odrzucenie przez tożsamość jest błędem", async () => {
    const { receipts } = client(409);
    await expect(receipts.sendDeletionReceipt(SUB, "cloud", DELETION, "deleted", {})).rejects.toThrow(
      ReceiptRejectedError,
    );
    await expect(receipts.sendExportPart(EXPORT, "cloud", Buffer.from("PK"), "x")).rejects.toThrow(/409/);
  });

  it("adres spoza pętli zwrotnej wymaga https", () => {
    expect(() => new HttpIdentityReceipts("http://tozsamosc.example", token)).toThrow(InsecureUrlError);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
