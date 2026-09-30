import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { APP_CONFIG, type AppConfig } from './config/config.js';
import { LOGGER } from './common/logger.js';
import { FIELD_CIPHER, FieldCipher } from './common/crypto.js';
import { DatabaseModule } from './database/database.module.js';
import { HealthController } from './health/health.controller.js';
import { AuthGuard, jwksProvider } from './auth/auth.guard.js';
import { PlansService } from './plans/plans.service.js';
import { ProviderKeysService } from './keys/provider-keys.service.js';
import { UsageService } from './usage/usage.service.js';
import { ModelGateway } from './gateway/model-gateway.js';
import { ChatService } from './chat/chat.service.js';
import { ChatController } from './chat/chat.controller.js';
import { DocumentsService } from './documents/documents.service.js';
import { AssistantController } from './assistant.controller.js';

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
      imports: [CoreModule.forRoot(config, logger), DatabaseModule],
      controllers: [HealthController, ChatController, AssistantController],
      providers: [
        jwksProvider,
        AuthGuard,
        PlansService,
        ProviderKeysService,
        UsageService,
        ModelGateway,
        ChatService,
        DocumentsService,
      ],
    };
  }
}
