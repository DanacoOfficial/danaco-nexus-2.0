import { Injectable } from '@nestjs/common';
import { DomainError } from './problem.js';

export interface RateLimitRule {
  readonly name: string;
  readonly limit: number;
  readonly windowSeconds: number;
}

export const RATE_LIMITS = {
  sync: { name: 'sync', limit: 600, windowSeconds: 60 },
} as const satisfies Record<string, RateLimitRule>;

export const RATE_LIMITER = Symbol('RATE_LIMITER');

export interface RateLimiter {
  /** Rzuca 429 `rate_limited` z `retryAfter` (sekundy), gdy limit dla klucza jest wyczerpany. */
  consume(rule: RateLimitRule, subject: string): Promise<void>;
}

/**
 * Limit zapytań z przesuwnym oknem w pamięci procesu — serwer Sync działa jako jeden proces za Caddy
 * (systemd), bez Redis.
 */
@Injectable()
export class MemoryRateLimiter implements RateLimiter {
  private readonly windows = new Map<string, number[]>();

  constructor(private readonly now: () => number = Date.now) {}

  consume(rule: RateLimitRule, subject: string): Promise<void> {
    const key = `${rule.name}:${subject}`;
    const now = this.now();
    const windowMs = rule.windowSeconds * 1000;
    const hits = (this.windows.get(key) ?? []).filter((time) => now - time < windowMs);
    if (hits.length >= rule.limit) {
      this.windows.set(key, hits);
      const retryAfterMs = windowMs - (now - Math.min(...hits));
      return Promise.reject(
        new DomainError('rate_limited', 429, 'Too Many Requests', 'Przekroczono limit zapytań', {
          retryAfter: Math.max(1, Math.ceil(retryAfterMs / 1000)),
        }),
      );
    }
    hits.push(now);
    this.windows.set(key, hits);
    return Promise.resolve();
  }
}
