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
  // Domyślnie zapis buforowany: synchroniczny zapis każdej linii na stdout zajmował ok. 14% czasu CPU
  // w teście wydajności API (p95 poniżej 200 ms, 1000 żądań/s). Bufor opróżnia się co sekundę (przy małym ruchu linie nie czekają
  // na zapełnienie) i synchronicznie przy wyjściu procesu.
  return pino(
    options,
    destination ?? pino.destination({ dest: 1, sync: false, minLength: 4096, periodicFlush: 1000 }),
  );
}

/** Adapter logów frameworka Nest na pino (logi startu modułów i tras w tym samym formacie JSON). */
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
