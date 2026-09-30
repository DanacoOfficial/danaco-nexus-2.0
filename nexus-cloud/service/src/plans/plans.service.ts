import { Inject, Injectable } from '@nestjs/common';
import { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

const plansSchema = z.object({
  items: z.array(
    z.object({
      id: z.string(),
      limits: z.object({
        cloudStorageBytes: z.number().int(),
        cloudMaxFileBytes: z.number().int(),
        fileVersionsRetentionDays: z.number().int(),
      }),
    }),
  ),
});

export type CloudLimits = z.infer<typeof plansSchema>['items'][number]['limits'];

const REFRESH_MS = 10 * 60 * 1000;

/**
 * Limity planów z Nexus Account (`GET /v1/plans`) — jedno źródło prawdy dla wszystkich usług (ADR-0021).
 * Buforowane 10 minut; przy niedostępności Account obowiązują ostatnio pobrane wartości.
 */
@Injectable()
export class PlansService {
  private cache: { fetchedAt: number; plans: Map<string, CloudLimits> } | undefined;

  constructor(@Inject(APP_CONFIG) private readonly config: AppConfig) {}

  private async refresh(): Promise<Map<string, CloudLimits>> {
    const response = await fetch(new URL('/v1/plans', this.config.ACCOUNT_INTERNAL_URL), {
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) throw new Error(`Account /v1/plans: HTTP ${response.status}`);
    const { items } = plansSchema.parse(await response.json());
    const plans = new Map(items.map((item) => [item.id, item.limits]));
    this.cache = { fetchedAt: Date.now(), plans };
    return plans;
  }

  async limits(plan: string): Promise<CloudLimits> {
    let plans = this.cache?.plans;
    if (this.cache === undefined || Date.now() - this.cache.fetchedAt > REFRESH_MS) {
      try {
        plans = await this.refresh();
      } catch (error) {
        if (plans === undefined) {
          throw new DomainError(
            'plans_unavailable',
            503,
            'Service Unavailable',
            'Limity planów są chwilowo niedostępne',
            {
              cause: String(error),
            },
          );
        }
      }
    }
    const limits = plans?.get(plan) ?? plans?.get('free');
    if (limits === undefined)
      throw new DomainError('plans_unavailable', 503, 'Service Unavailable', 'Brak limitów planu');
    return limits;
  }
}
