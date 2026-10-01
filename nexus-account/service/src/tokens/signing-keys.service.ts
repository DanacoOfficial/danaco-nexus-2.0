import { Inject, Injectable } from '@nestjs/common';
import { and, desc, isNull, lt, or, gt } from 'drizzle-orm';
import {
  exportJWK,
  exportPKCS8,
  generateKeyPair,
  importPKCS8,
  type JWK,
  type CryptoKey,
} from 'jose';
import { sql } from 'drizzle-orm';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { signingKeys } from '../database/schema.js';
import { FIELD_CIPHER, type FieldCipher } from '../common/crypto.js';
import { randomToken } from '../common/crypto.js';

export const SIGNING_ALGORITHM = 'ES256';
const CACHE_TTL_MS = 60_000;
/** Klucz blokady doradczej rotacji — dwie instancje nie wygenerują kluczy jednocześnie. */
const ROTATION_LOCK = 7_310_001;

export interface ActiveSigningKey {
  readonly kid: string;
  readonly privateKey: CryptoKey;
}

/**
 * Klucze podpisu tokenów ES256. Aktywny jest najnowszy; po `SIGNING_KEY_ROTATION_DAYS` powstaje nowy,
 * a poprzedni zostaje w JWKS jeszcze jeden okres rotacji (weryfikacja tokenów wydanych przed rotacją).
 */
@Injectable()
export class SigningKeyService {
  private cache: { key: ActiveSigningKey; publicJwks: JWK[]; loadedAt: number } | undefined;

  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(FIELD_CIPHER) private readonly cipher: FieldCipher,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  private get rotationMs(): number {
    return this.config.SIGNING_KEY_ROTATION_DAYS * 24 * 3600 * 1000;
  }

  async activeKey(): Promise<ActiveSigningKey> {
    return (await this.load()).key;
  }

  async publicJwks(): Promise<JWK[]> {
    return (await this.load()).publicJwks;
  }

  /** Czyści pamięć podręczną — wywoływane po rotacji i w testach. */
  invalidate(): void {
    this.cache = undefined;
  }

  private async load() {
    if (this.cache !== undefined && Date.now() - this.cache.loadedAt < CACHE_TTL_MS)
      return this.cache;
    await this.rotateIfNeeded();
    const now = new Date();
    const rows = await this.db
      .select()
      .from(signingKeys)
      .where(or(isNull(signingKeys.retiredAt), gt(signingKeys.retiredAt, now)))
      .orderBy(desc(signingKeys.activatedAt));
    const [active] = rows;
    if (active === undefined) throw new Error('Brak aktywnego klucza podpisu');
    const pem = this.cipher
      .decrypt(active.privateKeyEncrypted, `signing-key:${active.kid}`)
      .toString();
    this.cache = {
      key: { kid: active.kid, privateKey: await importPKCS8(pem, SIGNING_ALGORITHM) },
      publicJwks: rows.map((row) => row.publicJwk as JWK),
      loadedAt: Date.now(),
    };
    return this.cache;
  }

  async rotateIfNeeded(now = new Date()): Promise<boolean> {
    return this.db.transaction(async (tx) => {
      await tx.execute(sql`SELECT pg_advisory_xact_lock(${ROTATION_LOCK})`);
      const [latest] = await tx
        .select({ kid: signingKeys.kid, activatedAt: signingKeys.activatedAt })
        .from(signingKeys)
        .where(isNull(signingKeys.retiredAt))
        .orderBy(desc(signingKeys.activatedAt))
        .limit(1);
      if (latest !== undefined && now.getTime() - latest.activatedAt.getTime() < this.rotationMs)
        return false;
      const { publicKey, privateKey } = await generateKeyPair(SIGNING_ALGORITHM, {
        extractable: true,
      });
      const kid = randomToken(12);
      const publicJwk = {
        ...(await exportJWK(publicKey)),
        kid,
        alg: SIGNING_ALGORITHM,
        use: 'sig',
      };
      const pem = await exportPKCS8(privateKey);
      await tx.insert(signingKeys).values({
        kid,
        algorithm: SIGNING_ALGORITHM,
        publicJwk,
        privateKeyEncrypted: this.cipher.encrypt(Buffer.from(pem), `signing-key:${kid}`),
        activatedAt: now,
      });
      // Poprzednie klucze wycofujemy z opóźnieniem o jeden okres — tokeny nimi podpisane muszą dać się zweryfikować.
      await tx
        .update(signingKeys)
        .set({ retiredAt: new Date(now.getTime() + this.rotationMs) })
        .where(and(isNull(signingKeys.retiredAt), lt(signingKeys.activatedAt, now)));
      this.cache = undefined;
      return true;
    });
  }
}
