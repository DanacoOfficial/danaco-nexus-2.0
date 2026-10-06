import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { APP_CONFIG } from '../config/config.js';
import { FIELD_CIPHER, FieldCipher } from '../common/crypto.js';
import { LOGGER } from '../common/logger.js';
import { DatabaseModule } from '../database/database.module.js';
import { RateLimiter } from '../rate-limit/rate-limiter.js';
import { SyncService } from '../sync/sync.service.js';
import type { SyncConfig } from './config.js';
import { GaiaBridgeController } from './gaia-bridge.controller.js';
import { InternalController } from './internal.controller.js';
import { MemoryRateLimiter } from './memory-rate-limiter.js';
import { NexusSyncController } from './nexus-sync.controller.js';
import { NexusTokenGuard, nexusJwksFactory } from './nexus-token.guard.js';
import { SyncHealthController } from './sync-health.controller.js';

@Module({})
export class SyncCoreModule {
  static forRoot(config: SyncConfig, logger: Logger): DynamicModule {
    return {
      module: SyncCoreModule,
      global: true,
      providers: [
        { provide: APP_CONFIG, useValue: config },
        { provide: LOGGER, useValue: logger },
        { provide: FIELD_CIPHER, useValue: new FieldCipher(config.NEXUS_DATA_ENCRYPTION_KEYS) },
      ],
      exports: [APP_CONFIG, LOGGER, FIELD_CIPHER],
    };
  }
}

/**
 * Tryb serwera Sync Nexus One (ADR-0042): wyłącznie protokół Chromium Sync na tokenach Danaco Nexus,
 * warstwa zgodności tokenów Chromium z OIDC Nexusa (ADR-0050), wywołania wewnętrzne Nexusa i sondy zdrowia. Konta, płatności i pozostałe moduły Nexus Account
 * w tym trybie się nie uruchamiają.
 */
@Module({})
export class SyncAppModule {
  static forRoot(config: SyncConfig, logger: Logger): DynamicModule {
    return {
      module: SyncAppModule,
      imports: [SyncCoreModule.forRoot(config, logger), DatabaseModule],
      controllers: [
        SyncHealthController,
        NexusSyncController,
        InternalController,
        GaiaBridgeController,
      ],
      providers: [
        { provide: RateLimiter, useValue: new MemoryRateLimiter() },
        nexusJwksFactory,
        NexusTokenGuard,
        SyncService,
      ],
    };
  }
}
