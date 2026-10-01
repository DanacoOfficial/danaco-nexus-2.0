import { Inject, Injectable } from '@nestjs/common';
import { and, asc, eq } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { providerKeys } from '../database/schema.js';
import { FIELD_CIPHER, type FieldCipher } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import type { ProviderId } from '../config/config.js';

const associatedData = (userId: string, provider: string) => `provider-key:${userId}:${provider}`;

/** Klucze API dostawców podane przez użytkownika („przynieś własny klucz”): zużycie nie obciąża limitu planu. */
@Injectable()
export class ProviderKeysService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
  ) {}

  async list(userId: string) {
    const rows = await this.db
      .select({
        provider: providerKeys.provider,
        keyHint: providerKeys.keyHint,
        createdAt: providerKeys.createdAt,
      })
      .from(providerKeys)
      .where(eq(providerKeys.userId, userId))
      .orderBy(asc(providerKeys.provider));
    return rows.map((row) => ({ ...row, createdAt: row.createdAt.toISOString() }));
  }

  async put(userId: string, provider: ProviderId, apiKey: string) {
    if (provider === 'ollama') {
      throw new DomainError('key_not_supported', 400, 'Bad Request', 'Ollama nie używa kluczy API');
    }
    const keyEncrypted = this.cipher.encrypt(Buffer.from(apiKey), associatedData(userId, provider));
    const keyHint = `…${apiKey.slice(-4)}`;
    await this.db
      .insert(providerKeys)
      .values({ userId, provider, keyEncrypted, keyHint })
      .onConflictDoUpdate({
        target: [providerKeys.userId, providerKeys.provider],
        set: { keyEncrypted, keyHint, createdAt: new Date() },
      });
    return { provider, keyHint };
  }

  async remove(userId: string, provider: ProviderId): Promise<void> {
    const removed = await this.db
      .delete(providerKeys)
      .where(and(eq(providerKeys.userId, userId), eq(providerKeys.provider, provider)))
      .returning({ provider: providerKeys.provider });
    if (removed.length === 0) {
      throw new DomainError('key_not_found', 404, 'Not Found', 'Brak klucza dla tego dostawcy');
    }
  }

  async get(userId: string, provider: ProviderId): Promise<string | undefined> {
    const [row] = await this.db
      .select({ keyEncrypted: providerKeys.keyEncrypted })
      .from(providerKeys)
      .where(and(eq(providerKeys.userId, userId), eq(providerKeys.provider, provider)));
    return row === undefined
      ? undefined
      : this.cipher.decrypt(row.keyEncrypted, associatedData(userId, provider)).toString();
  }
}
