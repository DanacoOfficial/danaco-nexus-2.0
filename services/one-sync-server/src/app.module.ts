// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/app.module.ts
// Responsibility:   Implements app.module.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { InternalController } from './api/internal.controller.js';
import { NexusTokenGuard, nexusJwksFactory } from './token-guard/nexus-token.guard.js';
import { FIELD_CIPHER, FieldCipher } from './common/crypto.js';
import { LOGGER } from './common/logger.js';
import { MemoryRateLimiter, RATE_LIMITER } from './common/rate-limiter.js';
import { APP_CONFIG, type AppConfig } from './config/config.js';
import { DatabaseModule } from './database/database.module.js';
import { HealthController } from './health/health.controller.js';
import { SyncController } from './sync/sync.controller.js';
import { SyncService } from './sync/sync.service.js';
import { TokenBridgeController } from './token-bridge/token-bridge.controller.js';

@Module({})
export class CoreModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: CoreModule,
      global: true,
      providers: [
        { provide: APP_CONFIG, useValue: config },
        { provide: LOGGER, useValue: logger },
        {
          provide: FIELD_CIPHER,
          useValue: new FieldCipher(config.DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS),
        },
      ],
      exports: [APP_CONFIG, LOGGER, FIELD_CIPHER],
    };
  }
}

/**
 * Moduł zawiera serwer Sync Nexus One (ADR-0042): protokół Chromium Sync na tokenach Nexus Home, warstwę zgodności
 * tokenów Chromium z OIDC Nexusa (ADR-0050), wywołania wewnętrzne Nexusa i sondy zdrowia.
 */
@Module({})
export class AppModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: AppModule,
      imports: [CoreModule.forRoot(config, logger), DatabaseModule],
      controllers: [HealthController, SyncController, InternalController, TokenBridgeController],
      providers: [
        { provide: RATE_LIMITER, useValue: new MemoryRateLimiter() },
        nexusJwksFactory,
        NexusTokenGuard,
        SyncService,
      ],
    };
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
