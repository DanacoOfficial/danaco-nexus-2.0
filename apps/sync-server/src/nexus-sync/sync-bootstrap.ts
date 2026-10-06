import { NestFactory } from '@nestjs/core';
import { FastifyAdapter, type NestFastifyApplication } from '@nestjs/platform-fastify';
import fastifyHelmet from '@fastify/helmet';
import type { Logger } from 'pino';
import { randomUUID } from 'node:crypto';
import type { IncomingMessage } from 'node:http';
import { PinoNestLogger } from '../common/logger.js';
import { ProblemDetailsFilter } from '../common/problem.js';
import { SYNC_MAX_BODY_BYTES } from '../sync/sync.controller.js';
import type { SyncConfig } from './config.js';
import { SyncAppModule } from './sync-app.module.js';

/** Aplikacja HTTP trybu Sync Nexus One — za Caddy hosta na pętli zwrotnej. */
export async function createSyncApp(
  config: SyncConfig,
  logger: Logger,
): Promise<NestFastifyApplication> {
  const adapter = new FastifyAdapter({
    trustProxy: '127.0.0.1',
    bodyLimit: 64 * 1024,
    // Klient Chromium Sync wysyła żądania na `<sync_url>/command/` (z ukośnikiem).
    routerOptions: { ignoreTrailingSlash: true },
    genReqId: (request: IncomingMessage) => {
      const incoming = request.headers['x-request-id'];
      return typeof incoming === 'string' && /^[\w-]{8,64}$/.test(incoming)
        ? incoming
        : randomUUID();
    },
  });
  const app = await NestFactory.create<NestFastifyApplication>(
    SyncAppModule.forRoot(config, logger),
    adapter,
    { logger: new PinoNestLogger(logger), bufferLogs: false },
  );
  await app.register(fastifyHelmet, {
    contentSecurityPolicy: { directives: { defaultSrc: ["'none'"], frameAncestors: ["'none'"] } },
    hsts: { maxAge: 63072000, includeSubDomains: true },
    crossOriginResourcePolicy: { policy: 'same-site' },
    referrerPolicy: { policy: 'no-referrer' },
  });
  // Protokół Chromium Sync: surowe bajty protobuf.
  app
    .getHttpAdapter()
    .getInstance()
    .addContentTypeParser(
      ['application/octet-stream', 'application/x-protobuf'],
      { parseAs: 'buffer', bodyLimit: SYNC_MAX_BODY_BYTES },
      (_request, body, done) => {
        done(null, body);
      },
    );
  app.useGlobalFilters(new ProblemDetailsFilter(logger));
  app.enableShutdownHooks();
  return app;
}
