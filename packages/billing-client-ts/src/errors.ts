// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/errors.ts
// Responsibility:   Implements errors.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Problem } from "./types.ts";

export class BillingApiError extends Error {
  readonly status: number;
  readonly problem: Problem | null;
  readonly requestId: string | null;

  constructor(status: number, problem: Problem | null, requestId: string | null) {
    super(problem?.title ?? `nexus-billing odpowiedział statusem ${status}`);
    this.name = "BillingApiError";
    this.status = status;
    this.problem = problem;
    this.requestId = requestId;
  }
}

export class BillingNetworkError extends Error {
  constructor(message: string, options: { cause: unknown }) {
    super(message, options);
    this.name = "BillingNetworkError";
  }
}

export function isReauthenticationRequired(error: unknown): error is BillingApiError {
  return (
    error instanceof BillingApiError &&
    error.status === 401 &&
    error.problem?.["reason"] === "reauthentication"
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
