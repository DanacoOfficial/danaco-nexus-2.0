import 'reflect-metadata';
import { NestFactory } from '@nestjs/core';
import { loadConfig } from './config/config.js';
import { createLogger, PinoNestLogger } from './common/logger.js';
import { AppModule } from './app.module.js';
import { ChatService } from './chat/chat.service.js';

/** Zadanie cykliczne (CronJob, raz na dobę): trwałe usunięcie rozmów usuniętych przez użytkownika 30 dni temu. */
const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
const app = await NestFactory.createApplicationContext(AppModule.forRoot(config, logger), {
  logger: new PinoNestLogger(logger),
});
const conversations = await app.get(ChatService).purgeDeleted(30);
logger.info({ conversations }, 'nexus-assistant: konserwacja zakończona');
await app.close();
