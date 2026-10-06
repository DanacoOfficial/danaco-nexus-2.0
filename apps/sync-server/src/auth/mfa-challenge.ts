import { Inject, Injectable } from '@nestjs/common';
import type { Redis } from 'ioredis';
import { REDIS } from '../redis/redis.module.js';
import { randomToken } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import type { DeviceInfo } from '../sessions/session.service.js';
import type { AuthMethod } from '../tokens/token.service.js';

export type MfaMethod = 'totp' | 'passkey' | 'recovery';

export interface MfaChallenge {
  readonly userId: string;
  readonly methods: MfaMethod[];
  readonly firstFactor: AuthMethod;
  readonly device: DeviceInfo;
  readonly attempts: number;
  /** Wyzwanie WebAuthn wydane dla tego logowania (passkey jako drugi składnik). */
  readonly webauthnChallenge?: string;
}

const TTL_SECONDS = 300;
const MAX_ATTEMPTS = 5;
const key = (id: string) => `mfa-challenge:${id}`;
export const challengeExpired = () =>
  new DomainError(
    'mfa_challenge_invalid',
    401,
    'Unauthorized',
    'Wyzwanie MFA wygasło — zaloguj się ponownie',
  );

/** Stan między pierwszym a drugim składnikiem: w Redis, 5 minut, maks. 5 prób, jednorazowe. */
@Injectable()
export class MfaChallengeStore {
  constructor(@Inject(REDIS) private readonly redis: Redis) {}

  async create(challenge: Omit<MfaChallenge, 'attempts'>): Promise<string> {
    const id = randomToken();
    await this.redis.set(key(id), JSON.stringify({ ...challenge, attempts: 0 }), 'EX', TTL_SECONDS);
    return id;
  }

  async get(id: string): Promise<MfaChallenge> {
    const raw = await this.redis.get(key(id));
    if (raw === null) throw challengeExpired();
    return JSON.parse(raw) as MfaChallenge;
  }

  async update(id: string, changes: Partial<MfaChallenge>): Promise<void> {
    const current = await this.get(id);
    await this.redis.set(key(id), JSON.stringify({ ...current, ...changes }), 'KEEPTTL');
  }

  /** Nieudana próba; po wyczerpaniu limitu wyzwanie znika (atak słownikowy na kody wymaga ponownego hasła). */
  async fail(id: string): Promise<void> {
    const current = await this.get(id);
    if (current.attempts + 1 >= MAX_ATTEMPTS) await this.redis.del(key(id));
    else
      await this.redis.set(
        key(id),
        JSON.stringify({ ...current, attempts: current.attempts + 1 }),
        'KEEPTTL',
      );
  }

  /** Jednorazowe pobranie przy sukcesie — równoległe żądanie z tym samym wyzwaniem nie przejdzie. */
  async consume(id: string): Promise<MfaChallenge> {
    const raw = await this.redis.getdel(key(id));
    if (raw === null) throw challengeExpired();
    return JSON.parse(raw) as MfaChallenge;
  }
}
