import { Injectable } from '@nestjs/common';
import { DomainError } from '../common/problem.js';
import type { RateLimitRule } from '../rate-limit/rate-limiter.js';

/**
 * Limit zapytań z przesuwnym oknem w pamięci procesu — tryb Sync Nexus One działa jako jeden proces za Caddy
 * (systemd), bez Redis. Semantyka jak `RateLimiter` (429 `rate_limited` z `retryAfter`).
 */
@Injectable()
export class MemoryRateLimiter {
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
