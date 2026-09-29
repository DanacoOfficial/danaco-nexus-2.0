import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { APP_CONFIG, type AppConfig } from './config/config.js';
import { FIELD_CIPHER, FieldCipher } from './common/crypto.js';
import { LOGGER } from './common/logger.js';
import { DatabaseModule } from './database/database.module.js';
import { RedisModule } from './redis/redis.module.js';
import { HealthController } from './health/health.controller.js';

@Module({})
export class CoreModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: CoreModule,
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

@Module({})
export class AppModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: AppModule,
      imports: [CoreModule.forRoot(config, logger), DatabaseModule, RedisModule],
      controllers: [HealthController],
    };
  }
}
