// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/premium/guard.ts
// Responsibility:   Implements guard.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { EgressTargets } from "./matcher.js";
import type { GuardMode } from "./mode.js";

export const VIOLATIONS_METRIC = "nexus_app_contract_egress_violations_total";

export class PremiumEgressViolation extends Error {
  constructor(
    readonly targetId: string,
    readonly location: string,
  ) {
    super(`Aplikacja Free nie może wysyłać żądań do usługi Premium ${targetId}: ${location}`);
    this.name = "PremiumEgressViolation";
  }
}

export type WarningSink = (message: string) => void;

export class EgressGuard {
  private readonly counts = new Map<string, number>();

  constructor(
    readonly targets: EgressTargets,
    readonly mode: GuardMode,
    private readonly warn: WarningSink = (message) => process.emitWarning(message, "NexusPremiumEgress"),
  ) {}

  check(url: string): void {
    if (this.mode === "off") {
      return;
    }
    const target = this.targets.find(url);
    if (target === undefined) {
      return;
    }
    this.counts.set(target.id, (this.counts.get(target.id) ?? 0) + 1);
    const parsed = new URL(url);
    const location = `${parsed.hostname}${parsed.pathname}`;
    if (this.mode === "fail") {
      throw new PremiumEgressViolation(target.id, location);
    }
    this.warn(`żądanie do usługi Premium ${target.id}: ${location}`);
  }

  violations(targetId?: string): number {
    if (targetId !== undefined) {
      return this.counts.get(targetId) ?? 0;
    }
    return [...this.counts.values()].reduce((sum, count) => sum + count, 0);
  }

  metricsText(): string {
    const lines = [
      `# HELP ${VIOLATIONS_METRIC} Żądania aplikacji Free do hostów i tras usług Premium.`,
      `# TYPE ${VIOLATIONS_METRIC} counter`,
      ...[...this.counts.entries()]
        .sort(([left], [right]) => left.localeCompare(right))
        .map(([name, count]) => `${VIOLATIONS_METRIC}{target="${name}"} ${count}`),
    ];
    return `${lines.join("\n")}\n`;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
