import 'reflect-metadata';
import { NestFactory } from '@nestjs/core';
import { loadConfig } from './config/config.js';
import { createLogger, PinoNestLogger } from './common/logger.js';
import { AppModule } from './app.module.js';
import { PrivacyService } from './privacy/privacy.service.js';

/**
 * Zadanie cykliczne (Kubernetes CronJob, raz na dobę): trwałe usunięcie kont po okresie karencji.
 * Uruchamiane osobno od serwera API, bez nasłuchu HTTP.
 */
const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
const context = await NestFactory.createApplicationContext(AppModule.forRoot(config, logger), {
  logger: new PinoNestLogger(logger),
});
try {
  const purged = await context.get(PrivacyService).purgeDue();
  logger.info({ purged }, 'Usunięto konta po okresie karencji');
} finally {
  await context.close();
}
