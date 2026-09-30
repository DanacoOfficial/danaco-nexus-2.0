import 'reflect-metadata';
import { NestFactory } from '@nestjs/core';
import { loadConfig } from './config/config.js';
import { createLogger, PinoNestLogger } from './common/logger.js';
import { AppModule } from './app.module.js';
import { NodesService } from './files/nodes.service.js';
import { UploadsService } from './files/uploads.service.js';
import { VersionsService } from './files/versions.service.js';

/**
 * Zadanie cykliczne (CronJob Kubernetes, raz na godzinę): przeterminowane uploady, kosz po okresie
 * przechowywania i wersje historyczne po okresie wynikającym z planu.
 */
const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
const app = await NestFactory.createApplicationContext(AppModule.forRoot(config, logger), {
  logger: new PinoNestLogger(logger),
});
const uploads = await app.get(UploadsService).abortExpired();
const trash = await app.get(NodesService).purgeTrash(config.TRASH_RETENTION_DAYS);
const versions = await app.get(VersionsService).purgeExpired();
logger.info({ uploads, trash, versions }, 'nexus-cloud: konserwacja zakończona');
await app.close();
