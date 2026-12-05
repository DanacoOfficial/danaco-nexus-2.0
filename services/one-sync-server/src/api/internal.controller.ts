// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { Controller, Headers, HttpCode, Inject, Param, ParseUUIDPipe, Post } from '@nestjs/common';
import { createHash, timingSafeEqual } from 'node:crypto';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';
import { SyncService } from '../sync/sync.service.js';

const digest = (value: string) => createHash('sha256').update(value).digest();

/**
 * Wywołania Danaco Nexus przez pętlę zwrotną (Caddy zwraca 404 na `/internal/*` z zewnątrz):
 * usunięcie konta Nexusa kasuje jego dane Sync. Idempotentne — konto bez danych też daje 204.
 */
@Controller('internal')
export class InternalController {
  constructor(
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly sync: SyncService,
  ) {}

  @Post('accounts/:sub/delete')
  @HttpCode(204)
  async deleteAccount(
    @Param('sub', new ParseUUIDPipe()) sub: string,
    @Headers('x-nexus-one-secret') secret: string | undefined,
  ): Promise<void> {
    if (
      secret === undefined ||
      !timingSafeEqual(digest(secret), digest(this.config.NEXUS_ONE_SYNC_SECRET))
    ) {
      throw new DomainError('forbidden', 403, 'Forbidden', 'Nieprawidłowy sekret wywołania');
    }
    await this.sync.deleteAccount(sub.toLowerCase());
  }
}
