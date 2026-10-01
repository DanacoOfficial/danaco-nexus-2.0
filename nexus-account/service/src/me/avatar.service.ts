import { Inject, Injectable } from '@nestjs/common';
import { eq } from 'drizzle-orm';
import sharp from 'sharp';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { users } from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { TokenService } from '../tokens/token.service.js';

export const AVATAR_MAX_BYTES = 5 * 1024 * 1024;
const AVATAR_SIZE = 512;
const MAX_INPUT_PIXELS = 40_000_000;
const ACCEPTED_FORMATS = new Set(['jpeg', 'png', 'webp', 'avif', 'gif', 'heif']);

const invalidImage = () =>
  new DomainError('invalid_image', 400, 'Bad Request', 'Plik nie jest obsługiwanym obrazem');
const cloudUnavailable = () =>
  new DomainError('cloud_unavailable', 502, 'Bad Gateway', 'Nexus Cloud nie przyjął awatara');

/**
 * Awatar: dekodowanie i walidacja po stronie Account (format, limit pikseli — ochrona przed
 * „bombą dekompresyjną”), usunięcie metadanych (EXIF z lokalizacją), kadr kwadratowy 512 px WebP;
 * plik zapisuje Nexus Cloud (magazyn obiektowy), Account przechowuje wyłącznie klucz obiektu.
 */
@Injectable()
export class AvatarService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly tokens: TokenService,
  ) {}

  async process(input: Buffer): Promise<Buffer> {
    if (input.length === 0 || input.length > AVATAR_MAX_BYTES) throw invalidImage();
    let format: string | undefined;
    try {
      format = (await sharp(input, { limitInputPixels: MAX_INPUT_PIXELS }).metadata()).format;
    } catch {
      throw invalidImage();
    }
    if (format === undefined || !ACCEPTED_FORMATS.has(format)) throw invalidImage();
    try {
      return await sharp(input, { limitInputPixels: MAX_INPUT_PIXELS, animated: false })
        .rotate()
        .resize(AVATAR_SIZE, AVATAR_SIZE, { fit: 'cover', position: 'attention' })
        .webp({ quality: 85 })
        .toBuffer();
    } catch {
      throw invalidImage();
    }
  }

  private async cloud(userId: string, method: 'PUT' | 'GET' | 'DELETE', body?: Buffer) {
    const token = await this.tokens.issueServiceToken(userId, 'cloud:avatar');
    try {
      return await fetch(
        new URL(`/internal/v1/avatars/${userId}`, this.config.CLOUD_INTERNAL_URL),
        {
          method,
          headers: {
            authorization: `Bearer ${token}`,
            ...(body === undefined ? {} : { 'content-type': 'image/webp' }),
          },
          ...(body === undefined ? {} : { body: new Uint8Array(body) }),
          signal: AbortSignal.timeout(10_000),
        },
      );
    } catch {
      throw cloudUnavailable();
    }
  }

  async upload(userId: string, input: Buffer): Promise<void> {
    const image = await this.process(input);
    const response = await this.cloud(userId, 'PUT', image);
    if (!response.ok) throw cloudUnavailable();
    const { key } = (await response.json()) as { key: string };
    await this.db
      .update(users)
      .set({ avatarKey: key, updatedAt: new Date() })
      .where(eq(users.id, userId));
  }

  async download(userId: string): Promise<Buffer> {
    const [user] = await this.db
      .select({ avatarKey: users.avatarKey })
      .from(users)
      .where(eq(users.id, userId));
    if (user?.avatarKey == null) {
      throw new DomainError('avatar_not_found', 404, 'Not Found', 'Konto nie ma awatara');
    }
    const response = await this.cloud(userId, 'GET');
    if (!response.ok) throw cloudUnavailable();
    return Buffer.from(await response.arrayBuffer());
  }

  async remove(userId: string): Promise<void> {
    const response = await this.cloud(userId, 'DELETE');
    if (!response.ok && response.status !== 404) throw cloudUnavailable();
    await this.db
      .update(users)
      .set({ avatarKey: null, updatedAt: new Date() })
      .where(eq(users.id, userId));
  }
}
