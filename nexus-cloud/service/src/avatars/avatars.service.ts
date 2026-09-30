import { Inject, Injectable } from '@nestjs/common';
import { eq } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { avatars } from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { ObjectStorage } from '../storage/object-storage.js';

/** Awatar przetworzony przez Account (WebP 256×256) nie przekracza tej wielkości. */
export const MAX_AVATAR_BYTES = 512 * 1024;

const avatarNotFound = () =>
  new DomainError('avatar_not_found', 404, 'Not Found', 'Konto nie ma awatara');

/** API wewnętrzne dla Nexus Account: przechowanie awatara konta w magazynie Cloud. */
@Injectable()
export class AvatarsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly storage: ObjectStorage,
  ) {}

  async put(userId: string, body: Buffer): Promise<{ key: string }> {
    if (body.length === 0 || body.length > MAX_AVATAR_BYTES) {
      throw new DomainError(
        'invalid_avatar',
        400,
        'Bad Request',
        'Awatar musi być obrazem WebP do 512 KiB',
      );
    }
    // Sygnatura kontenera RIFF/WEBP — Account wysyła wyłącznie przetworzony WebP.
    if (
      body.subarray(0, 4).toString('latin1') !== 'RIFF' ||
      body.subarray(8, 12).toString('latin1') !== 'WEBP'
    ) {
      throw new DomainError(
        'invalid_avatar',
        400,
        'Bad Request',
        'Awatar musi być obrazem WebP do 512 KiB',
      );
    }
    const key = `avatars/${userId}.webp`;
    await this.storage.put(key, body, 'image/webp');
    await this.db
      .insert(avatars)
      .values({ userId, objectKey: key, size: body.length })
      .onConflictDoUpdate({
        target: avatars.userId,
        set: { objectKey: key, size: body.length, updatedAt: new Date() },
      });
    return { key };
  }

  async get(userId: string) {
    const [row] = await this.db.select().from(avatars).where(eq(avatars.userId, userId));
    if (row === undefined) throw avatarNotFound();
    return this.storage.get(row.objectKey);
  }

  async remove(userId: string): Promise<void> {
    const [row] = await this.db.delete(avatars).where(eq(avatars.userId, userId)).returning();
    if (row === undefined) throw avatarNotFound();
    await this.storage.delete(row.objectKey);
  }
}
