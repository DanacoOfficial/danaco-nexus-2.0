import { Inject, Injectable } from '@nestjs/common';
import { and, eq, isNull } from 'drizzle-orm';
import { NobleCryptoPlugin, ScureBase32Plugin, TOTP, generateSecret, generateURI } from 'otplib';
import { DATABASE, type Database } from '../database/database.module.js';
import { recoveryCodes, totpFactors, users } from '../database/schema.js';
import { randomInt } from 'node:crypto';
import { FIELD_CIPHER, type FieldCipher, sha256 } from '../common/crypto.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';

const ISSUER = 'Nexus One';
export const RECOVERY_CODE_COUNT = 10;
/** Wtyczki otplib 13: HMAC (noble) i base32 (scure) — zweryfikowane wektorami RFC 6238 w testach. */
const TOTP_PLUGINS = { crypto: new NobleCryptoPlugin(), base32: new ScureBase32Plugin() };
const RECOVERY_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';

export const invalidCode = () =>
  new DomainError('invalid_mfa_code', 401, 'Unauthorized', 'Kod nieprawidłowy');

/** TOTP wg RFC 6238 (SHA-1, 6 cyfr, 30 s) — zgodny z Google Authenticator, Microsoft Authenticator, 1Password. */
@Injectable()
export class TotpService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
  ) {}

  async isEnabled(userId: string): Promise<boolean> {
    const [factor] = await this.db
      .select({ confirmedAt: totpFactors.confirmedAt })
      .from(totpFactors)
      .where(eq(totpFactors.userId, userId));
    return factor?.confirmedAt != null;
  }

  /** Nowy sekret (niepotwierdzony) — zastępuje poprzednie niedokończone włączanie. */
  async enroll(userId: string): Promise<{ secret: string; otpauthUri: string }> {
    if (await this.isEnabled(userId))
      throw new DomainError('totp_already_enabled', 409, 'Conflict', 'TOTP jest już włączone');
    const [user] = await this.db
      .select({ email: users.email })
      .from(users)
      .where(eq(users.id, userId));
    const secret = generateSecret({ length: 20 });
    const encrypted = this.cipher.encrypt(Buffer.from(secret), `totp:${userId}`);
    await this.db
      .insert(totpFactors)
      .values({ userId, secretEncrypted: encrypted })
      .onConflictDoUpdate({
        target: totpFactors.userId,
        set: { secretEncrypted: encrypted, confirmedAt: null, lastUsedStep: null },
      });
    return {
      secret,
      otpauthUri: generateURI({ issuer: ISSUER, label: String(user?.email), secret }),
    };
  }

  /** Potwierdzenie kodem z aplikacji włącza TOTP i wydaje kody zapasowe (pokazywane jednorazowo). */
  async confirm(userId: string, code: string): Promise<string[]> {
    const [factor] = await this.db.select().from(totpFactors).where(eq(totpFactors.userId, userId));
    if (factor === undefined)
      throw new DomainError(
        'totp_not_enrolled',
        409,
        'Conflict',
        'Najpierw rozpocznij włączanie TOTP',
      );
    if (factor.confirmedAt !== null)
      throw new DomainError('totp_already_enabled', 409, 'Conflict', 'TOTP jest już włączone');
    const step = await this.check(userId, factor.secretEncrypted, code, null);
    await this.db
      .update(totpFactors)
      .set({ confirmedAt: new Date(), lastUsedStep: step })
      .where(eq(totpFactors.userId, userId));
    return this.regenerateRecoveryCodes(userId);
  }

  /** Weryfikacja przy logowaniu: kod z bieżącego lub poprzedniego okna, każdy krok czasu tylko raz (ochrona przed powtórzeniem). */
  async verifyLogin(userId: string, code: string): Promise<void> {
    const [factor] = await this.db.select().from(totpFactors).where(eq(totpFactors.userId, userId));
    if (factor?.confirmedAt == null) throw invalidCode();
    const step = await this.check(userId, factor.secretEncrypted, code, factor.lastUsedStep);
    await this.db
      .update(totpFactors)
      .set({ lastUsedStep: step })
      .where(eq(totpFactors.userId, userId));
  }

  async disable(userId: string): Promise<void> {
    await this.db.delete(totpFactors).where(eq(totpFactors.userId, userId));
    await this.db.delete(recoveryCodes).where(eq(recoveryCodes.userId, userId));
  }

  private async check(
    userId: string,
    encrypted: Buffer,
    code: string,
    lastUsedStep: number | null,
  ): Promise<number> {
    if (!/^\d{6}$/.test(code)) throw invalidCode();
    const secret = this.cipher.decrypt(encrypted, `totp:${userId}`).toString();
    const totp = new TOTP({ secret, crypto: TOTP_PLUGINS.crypto, base32: TOTP_PLUGINS.base32 });
    const result = await totp.verify(code, {
      epochTolerance: 30,
      ...(lastUsedStep === null ? {} : { afterTimeStep: lastUsedStep }),
    });
    if (!result.valid) throw invalidCode();
    return result.timeStep;
  }

  /** 10 kodów po 10 znaków z 32-znakowego alfabetu bez znaków mylących (50 bitów entropii) — SHA-256 wystarcza, nie trzeba wolnego hasha. */
  async regenerateRecoveryCodes(userId: string): Promise<string[]> {
    const codes = Array.from({ length: RECOVERY_CODE_COUNT }, () =>
      Array.from({ length: 10 }, () =>
        RECOVERY_ALPHABET.charAt(randomInt(RECOVERY_ALPHABET.length)),
      ).join(''),
    );
    await this.db.transaction(async (tx) => {
      await tx.delete(recoveryCodes).where(eq(recoveryCodes.userId, userId));
      await tx
        .insert(recoveryCodes)
        .values(codes.map((code) => ({ id: newId(), userId, codeHash: sha256(code) })));
    });
    return codes.map((code) => `${code.slice(0, 5)}-${code.slice(5)}`);
  }

  async useRecoveryCode(userId: string, code: string): Promise<number> {
    const normalized = code.replace(/[\s-]/g, '').toUpperCase();
    const used = await this.db
      .update(recoveryCodes)
      .set({ usedAt: new Date() })
      .where(
        and(
          eq(recoveryCodes.userId, userId),
          eq(recoveryCodes.codeHash, sha256(normalized)),
          isNull(recoveryCodes.usedAt),
        ),
      )
      .returning({ id: recoveryCodes.id });
    if (used.length === 0) throw invalidCode();
    const remaining = await this.db
      .select({ id: recoveryCodes.id })
      .from(recoveryCodes)
      .where(and(eq(recoveryCodes.userId, userId), isNull(recoveryCodes.usedAt)));
    return remaining.length;
  }
}
