import { Inject, Injectable } from '@nestjs/common';
import argon2 from 'argon2';
import { createHash } from 'node:crypto';
import { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

/**
 * Argon2id wg OWASP Password Storage Cheat Sheet: m = 19 MiB, t = 2, p = 1.
 * Parametry zapisane są w hashu — podniesienie ich później nie unieważnia istniejących haseł (needsRehash).
 */
const ARGON2_OPTIONS = {
  type: argon2.argon2id,
  memoryCost: 19_456,
  timeCost: 2,
  parallelism: 1,
} as const;

/** ASVS 5.0 V6.2: min. 8 znaków (stosujemy 12), co najmniej 64 dozwolone, bez reguł składu, bez obcinania. */
export const passwordSchema = z.string().min(12).max(128);

@Injectable()
export class PasswordService {
  private dummyHash: Promise<string> | undefined;

  constructor(@Inject(APP_CONFIG) private readonly config: AppConfig) {}

  hash(password: string): Promise<string> {
    return argon2.hash(password, ARGON2_OPTIONS);
  }

  verify(hash: string, password: string): Promise<boolean> {
    return argon2.verify(hash, password);
  }

  needsRehash(hash: string): boolean {
    return argon2.needsRehash(hash, ARGON2_OPTIONS);
  }

  /** Weryfikacja na stałym hashu, gdy konto nie istnieje — czas odpowiedzi nie zdradza istnienia adresu. */
  async verifyAgainstDummy(password: string): Promise<void> {
    this.dummyHash ??= this.hash('nexus-dummy-password-for-timing');
    await argon2.verify(await this.dummyHash, password);
  }

  /** Odrzuca hasła z publicznych wycieków (Have I Been Pwned, zakres k-anonimowy). Awaria usługi nie blokuje rejestracji. */
  async assertNotBreached(password: string): Promise<void> {
    if (this.config.PWNED_PASSWORDS_URL === 'disabled') return;
    const digest = createHash('sha1').update(password).digest('hex').toUpperCase();
    const prefix = digest.slice(0, 5);
    const suffix = digest.slice(5);
    let body: string;
    try {
      const response = await fetch(`${this.config.PWNED_PASSWORDS_URL}/range/${prefix}`, {
        headers: { 'add-padding': 'true', 'user-agent': 'nexus-account' },
        signal: AbortSignal.timeout(2000),
      });
      if (!response.ok) return;
      body = await response.text();
    } catch {
      return;
    }
    const found = body.split('\n').some((line) => {
      const [hashSuffix, count] = line.trim().split(':');
      return hashSuffix === suffix && Number(count) > 0;
    });
    if (found) {
      throw new DomainError(
        'password_breached',
        400,
        'Bad Request',
        'To hasło występuje w publicznych wyciekach — wybierz inne',
      );
    }
  }
}
