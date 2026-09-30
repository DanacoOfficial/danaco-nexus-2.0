import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { APP_CONFIG, type AppConfig } from './config/config.js';
import { LOGGER } from './common/logger.js';
import { DatabaseModule } from './database/database.module.js';
import { HealthController } from './health/health.controller.js';
import { AuthGuard, jwksProvider } from './auth/auth.guard.js';
import { ObjectStorage } from './storage/object-storage.js';
import { ClamAvScanner } from './scanning/clamav.js';
import { PlansService } from './plans/plans.service.js';
import { NodesService } from './files/nodes.service.js';
import { UploadsService } from './files/uploads.service.js';
import { VersionsService } from './files/versions.service.js';
import { FilesController, UploadsController } from './files/files.controller.js';
import { SharesService } from './shares/shares.service.js';
import { PublicSharesController, SharesController } from './shares/shares.controller.js';
import { BackupsService } from './backups/backups.service.js';
import { BackupsController } from './backups/backups.controller.js';
import { AvatarsService } from './avatars/avatars.service.js';
import { AvatarsController } from './avatars/avatars.controller.js';

@Module({})
export class CoreModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: CoreModule,
      global: true,
      providers: [
        { provide: APP_CONFIG, useValue: config },
        { provide: LOGGER, useValue: logger },
      ],
      exports: [APP_CONFIG, LOGGER],
    };
  }
}

@Module({})
export class AppModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: AppModule,
      imports: [CoreModule.forRoot(config, logger), DatabaseModule],
      controllers: [
        HealthController,
        FilesController,
        UploadsController,
        SharesController,
        PublicSharesController,
        BackupsController,
        AvatarsController,
      ],
      providers: [
        jwksProvider,
        AuthGuard,
        ObjectStorage,
        ClamAvScanner,
        PlansService,
        NodesService,
        UploadsService,
        VersionsService,
        SharesService,
        BackupsService,
        AvatarsService,
      ],
    };
  }
}
