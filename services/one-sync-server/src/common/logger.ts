// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/common/logger.ts
// Responsibility:   Implements logger.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import pino, { type DestinationStream, type Logger } from 'pino';
import type { LoggerService } from '@nestjs/common';

export function createLogger(level: string, destination?: DestinationStream): Logger {
  const options: pino.LoggerOptions = {
    level,
    base: { service: 'nexus-one-sync-server' },
    timestamp: pino.stdTimeFunctions.isoTime,
    // Sekrety nigdy nie trafiają do logów, nawet gdy obiekt żądania zostanie zalogowany w całości.
    redact: {
      paths: [
        'req.headers.authorization',
        'req.headers.x-nexus-one-secret',
        '*.refreshToken',
        '*.accessToken',
        '*.secret',
      ],
      censor: '[ukryte]',
    },
  };
  // Domyślnie zapis buforowany: synchroniczny zapis każdej linii na stdout zajmował około 14% czasu CPU w teście
  // obciążeniowym. Bufor opróżnia się co sekundę (przy małym ruchu linie nie czekają
  // na zapełnienie) i synchronicznie przy wyjściu procesu.
  return pino(
    options,
    destination ?? pino.destination({ dest: 1, sync: false, minLength: 4096, periodicFlush: 1000 }),
  );
}

/** Klasa jest adapterem logów frameworka Nest na pino (logi startu modułów i tras w tym samym formacie JSON). */
export class PinoNestLogger implements LoggerService {
  constructor(private readonly logger: Logger) {}
  log(message: unknown, context?: string): void {
    this.logger.info({ context }, String(message));
  }
  error(message: unknown, trace?: string, context?: string): void {
    this.logger.error({ context, trace }, String(message));
  }
  warn(message: unknown, context?: string): void {
    this.logger.warn({ context }, String(message));
  }
  debug(message: unknown, context?: string): void {
    this.logger.debug({ context }, String(message));
  }
  verbose(message: unknown, context?: string): void {
    this.logger.trace({ context }, String(message));
  }
}

export const LOGGER = Symbol('LOGGER');

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
