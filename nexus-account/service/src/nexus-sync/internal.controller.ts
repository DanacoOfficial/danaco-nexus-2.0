import { Controller, Headers, HttpCode, Inject, Param, ParseUUIDPipe, Post } from '@nestjs/common';
import { ApiExcludeController } from '@nestjs/swagger';
import { createHash, timingSafeEqual } from 'node:crypto';
import { APP_CONFIG } from '../config/config.js';
import { DomainError } from '../common/problem.js';
import { SyncService } from '../sync/sync.service.js';
import type { SyncConfig } from './config.js';

const digest = (value: string) => createHash('sha256').update(value).digest();

/**
 * Wywołania Danaco Nexus przez pętlę zwrotną (Caddy zwraca 404 na `/wewnetrzne/*` z zewnątrz):
 * usunięcie konta Nexusa kasuje jego dane Sync. Idempotentne — konto bez danych też daje 204.
 */
@ApiExcludeController()
@Controller('wewnetrzne')
export class InternalController {
  constructor(
    @Inject(APP_CONFIG) private readonly config: SyncConfig,
    private readonly sync: SyncService,
  ) {}

  @Post('konta/:sub/usun')
  @HttpCode(204)
  async deleteAccount(
    @Param('sub', new ParseUUIDPipe()) sub: string,
    @Headers('x-nexus-one-sekret') secret: string | undefined,
  ): Promise<void> {
    if (
      secret === undefined ||
      !timingSafeEqual(digest(secret), digest(this.config.NEXUS_ONE_SYNC_SEKRET))
    ) {
      throw new DomainError('forbidden', 403, 'Forbidden', 'Nieprawidłowy sekret wywołania');
    }
    await this.sync.deleteAccount(sub.toLowerCase());
  }
}
