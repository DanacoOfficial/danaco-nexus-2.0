import { describe, expect, it, vi } from 'vitest';
import { BadRequestException, NotFoundException } from '@nestjs/common';
import { createLogger, PinoNestLogger } from '../src/common/logger.js';
import { DomainError, ProblemDetailsFilter, toProblem } from '../src/common/problem.js';
import { HealthController } from '../src/health/health.controller.js';
import { startTelemetry } from '../src/telemetry.js';
import type { AppConfig } from '../src/config/config.js';

describe('logi', () => {
  it('adapter Nest zapisuje wszystkie poziomy i ukrywa sekrety', () => {
    const lines: string[] = [];
    const logger = createLogger('trace', { write: (line: string) => void lines.push(line) });
    const nest = new PinoNestLogger(logger);
    nest.log('a', 'Ctx');
    nest.error('b', 'stos', 'Ctx');
    nest.warn('c');
    nest.debug('d');
    nest.verbose('e');
    logger.info({ body: { password: 'tajne' } }, 'f');
    expect(lines).toHaveLength(6);
    expect(lines[5]).not.toContain('tajne');
    expect(lines[0]).toContain('"service":"nexus-cloud"');
  });
});

describe('problem+json', () => {
  it('błąd domenowy bez szczegółu', () => {
    const problem = toProblem(new DomainError('x', 409, 'Conflict'), '/x', 'r');
    expect(problem).toMatchObject({ code: 'x', status: 409 });
    expect(problem).not.toHaveProperty('detail');
  });

  it('mapuje błędy HTTP Nest i błędy walidacji', () => {
    expect(toProblem(new NotFoundException(), '/x', 'r')).toMatchObject({
      status: 404,
      code: 'not_found',
    });
    expect(toProblem(new BadRequestException(['pole']), '/x', 'r')).toMatchObject({
      code: 'validation_failed',
      errors: ['pole'],
    });
    const teapot = toProblem(
      new (class extends NotFoundException {
        override getStatus() {
          return 418;
        }
        override getResponse() {
          return 'tekst';
        }
      })(),
      '/x',
      undefined,
    );
    expect(teapot).toMatchObject({ status: 418, code: 'http_error' });
  });

  it('filtr loguje 5xx bez ujawniania szczegółów', () => {
    const lines: string[] = [];
    const filter = new ProblemDetailsFilter(
      createLogger('error', { write: (line: string) => void lines.push(line) }),
    );
    const reply = {
      status: vi.fn().mockReturnThis(),
      header: vi.fn().mockReturnThis(),
      send: vi.fn(),
    };
    const host = {
      switchToHttp: () => ({
        getRequest: () => ({ url: '/x', id: 'r1' }),
        getResponse: () => reply,
      }),
    };
    filter.catch(new Error('magazyn nie odpowiada'), host as never);
    expect(reply.status).toHaveBeenCalledWith(500);
    expect(JSON.stringify(reply.send.mock.calls[0]?.[0])).not.toContain('magazyn');
    expect(lines[0]).toContain('magazyn nie odpowiada');
  });
});

describe('zależności', () => {
  it('sonda gotowości zgłasza 503 przy niedostępnym magazynie', async () => {
    const pool = { query: vi.fn().mockResolvedValue({}) };
    const storage = { ping: vi.fn().mockRejectedValue(new Error('down')) };
    await expect(
      new HealthController(pool as never, storage as never).ready(),
    ).rejects.toMatchObject({ status: 503 });
  });

  it('telemetria wyłączona bez kolektora, włączona z adresem OTLP', async () => {
    const base = { NEXUS_REGION: 'eu-central', NODE_ENV: 'test' } as AppConfig;
    expect(startTelemetry(base)).toBeUndefined();
    const sdk = startTelemetry({ ...base, OTEL_EXPORTER_OTLP_ENDPOINT: 'http://127.0.0.1:4318' });
    expect(sdk).toBeDefined();
    await sdk?.shutdown();
  });
});
