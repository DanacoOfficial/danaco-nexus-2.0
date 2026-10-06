import { Inject, Injectable } from '@nestjs/common';
import type { Redis } from 'ioredis';
import { REDIS } from '../redis/redis.module.js';
import { DomainError } from '../common/problem.js';

/**
 * Limit okna przesuwnego na sortowanym zbiorze Redis: atomowo (skrypt Lua) usuwa wpisy spoza okna,
 * liczy pozostałe i dodaje bieżący. Działa poprawnie przy wielu instancjach usługi.
 */
const SLIDING_WINDOW = `
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]
redis.call('ZREMRANGEBYSCORE', key, 0, now - window)
local count = redis.call('ZCARD', key)
if count >= limit then
  local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
  return {0, tonumber(oldest[2]) + window - now}
end
redis.call('ZADD', key, now, member)
redis.call('PEXPIRE', key, window)
return {1, 0}
`;

export interface RateLimitRule {
  readonly name: string;
  readonly limit: number;
  readonly windowSeconds: number;
}

export const RATE_LIMITS = {
  login: { name: 'login', limit: 10, windowSeconds: 60 },
  loginPerAccount: { name: 'login-account', limit: 20, windowSeconds: 900 },
  register: { name: 'register', limit: 5, windowSeconds: 3600 },
  mfa: { name: 'mfa', limit: 10, windowSeconds: 300 },
  emailSend: { name: 'email', limit: 3, windowSeconds: 900 },
  refresh: { name: 'refresh', limit: 60, windowSeconds: 60 },
  sync: { name: 'sync', limit: 600, windowSeconds: 60 },
  dataExport: { name: 'data-export', limit: 3, windowSeconds: 24 * 3600 },
} as const satisfies Record<string, RateLimitRule>;

/** Klucz limitu per klient; żądania bez rozpoznanego adresu dzielą jeden wspólny limit. */
export function clientKey(context: { readonly ip: string | undefined }): string {
  return context.ip ?? 'unknown';
}

@Injectable()
export class RateLimiter {
  private sequence = 0;

  constructor(@Inject(REDIS) private readonly redis: Redis) {}

  /** Rzuca 429 `rate_limited` z `retryAfter` (sekundy), gdy limit dla klucza jest wyczerpany. */
  async consume(rule: RateLimitRule, subject: string): Promise<void> {
    const now = Date.now();
    const member = `${now}-${process.pid}-${++this.sequence}`;
    const [allowed, retryAfterMs] = (await this.redis.eval(
      SLIDING_WINDOW,
      1,
      `rate:${rule.name}:${subject}`,
      now,
      rule.windowSeconds * 1000,
      rule.limit,
      member,
    )) as [number, number];
    if (allowed === 0) {
      throw new DomainError(
        'rate_limited',
        429,
        'Too Many Requests',
        'Przekroczono limit zapytań',
        {
          retryAfter: Math.max(1, Math.ceil(retryAfterMs / 1000)),
        },
      );
    }
  }

  async reset(rule: RateLimitRule, subject: string): Promise<void> {
    await this.redis.del(`rate:${rule.name}:${subject}`);
  }
}
