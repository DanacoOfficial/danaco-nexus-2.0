import { StandardSchemaValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { FastifyAdapter, type NestFastifyApplication } from '@nestjs/platform-fastify';
import fastifyCookie from '@fastify/cookie';
import fastifyHelmet from '@fastify/helmet';
import type { Logger } from 'pino';
import { randomUUID } from 'node:crypto';
import type { IncomingMessage } from 'node:http';
import { AppModule } from './app.module.js';
import type { AppConfig } from './config/config.js';
import { PinoNestLogger } from './common/logger.js';
import { ProblemDetailsFilter } from './common/problem.js';
import { AVATAR_MAX_BYTES } from './me/avatar.service.js';
import { SYNC_MAX_BODY_BYTES } from './sync/sync.controller.js';
import { registerBrowserSigninCors } from './browser/browser-signin-cors.js';

export async function createApp(
  config: AppConfig,
  logger: Logger,
): Promise<NestFastifyApplication> {
  const adapter = new FastifyAdapter({
    // Za Nginx/ingress: adres klienta z X-Forwarded-For (limity zapytań, audyt).
    trustProxy: true,
    bodyLimit: 1024 * 1024,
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
    AppModule.forRoot(config, logger),
    adapter,
    {
      logger: new PinoNestLogger(logger),
      bufferLogs: false,
      // Surowa treść żądania do weryfikacji podpisu webhooka płatności.
      rawBody: true,
    },
  );
  await app.register(fastifyCookie);
  await app.register(fastifyHelmet, {
    // API zwraca JSON; CSP blokuje interpretację odpowiedzi jako dokumentu (portal ma własną CSP w Nginx).
    contentSecurityPolicy: { directives: { defaultSrc: ["'none'"], frameAncestors: ["'none'"] } },
    hsts: { maxAge: 63072000, includeSubDomains: true, preload: true },
    crossOriginResourcePolicy: { policy: 'same-site' },
    referrerPolicy: { policy: 'no-referrer' },
  });
  // Obrazy (awatar) jako surowe bajty; limit wyższy niż ogólny limit treści JSON.
  app
    .getHttpAdapter()
    .getInstance()
    .addContentTypeParser(
      /^image\/[a-z0-9.+-]+$/,
      { parseAs: 'buffer', bodyLimit: AVATAR_MAX_BYTES },
      (_request, body, done) => {
        done(null, body);
      },
    );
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
  registerBrowserSigninCors(app.getHttpAdapter().getInstance(), config.BROWSER_SIGNIN_ORIGIN);
  app.useGlobalPipes(new StandardSchemaValidationPipe());
  app.useGlobalFilters(new ProblemDetailsFilter(logger));
  app.enableShutdownHooks();
  return app;
}
