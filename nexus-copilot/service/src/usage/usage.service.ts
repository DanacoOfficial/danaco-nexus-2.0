import { Inject, Injectable } from '@nestjs/common';
import { and, eq, gte, sql } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { usageDaily } from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { PlansService } from '../plans/plans.service.js';

const today = (now: Date) => now.toISOString().slice(0, 10);
const monthStart = (now: Date) => `${now.toISOString().slice(0, 7)}-01`;

/**
 * Limity tokenów modeli serwerowych: suma miesiąca kalendarzowego (UTC) z `usage_daily` wobec limitu planu.
 * Liczniki w PostgreSQL (upsert z inkrementacją) — bez Redisa: jedna usługa, jedno źródło prawdy (ADR-0025).
 */
@Injectable()
export class UsageService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly plans: PlansService,
  ) {}

  async summary(userId: string, plan: string, now = new Date()) {
    const [row] = await this.db
      .select({
        inputTokens: sql<string>`coalesce(sum(${usageDaily.inputTokens}), 0)`,
        outputTokens: sql<string>`coalesce(sum(${usageDaily.outputTokens}), 0)`,
        requests: sql<string>`coalesce(sum(${usageDaily.requests}), 0)`,
      })
      .from(usageDaily)
      .where(and(eq(usageDaily.userId, userId), gte(usageDaily.day, monthStart(now))));
    const limits = await this.plans.limits(plan);
    const used = Number(row?.inputTokens) + Number(row?.outputTokens);
    return {
      periodStart: monthStart(now),
      usedTokens: used,
      limitTokens: limits.assistantMonthlyTokens,
      requests: Number(row?.requests),
    };
  }

  /** Przed wywołaniem modelu serwerowego: limit miesiąca nie może być wyczerpany. */
  async assertWithinLimit(userId: string, plan: string): Promise<void> {
    const summary = await this.summary(userId, plan);
    if (summary.usedTokens >= summary.limitTokens) {
      throw new DomainError(
        'quota_exceeded',
        429,
        'Too Many Requests',
        'Wyczerpano miesięczny limit asystenta',
        {
          limitTokens: summary.limitTokens,
          periodStart: summary.periodStart,
        },
      );
    }
  }

  async record(
    userId: string,
    inputTokens: number,
    outputTokens: number,
    now = new Date(),
  ): Promise<void> {
    await this.db
      .insert(usageDaily)
      .values({ userId, day: today(now), inputTokens, outputTokens, requests: 1 })
      .onConflictDoUpdate({
        target: [usageDaily.userId, usageDaily.day],
        set: {
          inputTokens: sql`${usageDaily.inputTokens} + ${inputTokens}`,
          outputTokens: sql`${usageDaily.outputTokens} + ${outputTokens}`,
          requests: sql`${usageDaily.requests} + 1`,
        },
      });
  }
}
