import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { HttpException, NotFoundException } from '@nestjs/common';
import { ConfigError, loadConfig } from '../src/config/config.js';
import { DomainError, toProblem } from '../src/common/problem.js';
import { FieldCipher, randomToken, safeEqual, sha256 } from '../src/common/crypto.js';
import { PinoNestLogger, createLogger } from '../src/common/logger.js';
import { buildOpenApiDocument } from '../src/openapi-document.js';
import { startTestApp, testConfig, TEST_KEY, type TestApp } from './app.js';

describe('konfiguracja', () => {
  it('wczytuje poprawne środowisko z wartościami domyślnymi', () => {
    const config = testConfig();
    expect(config.PORT).toBe(8080);
    expect(config.ACCESS_TOKEN_TTL_SECONDS).toBe(600);
    expect(config.WEBAUTHN_ORIGINS).toEqual(['https://account.test']);
    expect(config.NEXUS_DATA_ENCRYPTION_KEYS[0]?.id).toBe('k1');
  });

  it('odrzuca brakujące i błędne zmienne z opisem', () => {
    expect(() => loadConfig({})).toThrow(ConfigError);
    expect(() => testConfig({ NEXUS_DATA_ENCRYPTION_KEYS: 'k1:krotki' })).toThrow(
      'NEXUS_DATA_ENCRYPTION_KEYS: format',
    );
    expect(() => testConfig({ NEXUS_DATA_ENCRYPTION_KEYS: `Zły kid:${TEST_KEY}` })).toThrow(
      'format',
    );
    expect(() => testConfig({ PORT: '70000' })).toThrow('PORT');
  });
});

describe('FieldCipher', () => {
  const k1 = { id: 'k1', key: Buffer.alloc(32, 1) };
  const k2 = { id: 'k2', key: Buffer.alloc(32, 2) };

  it('szyfruje z danymi powiązanymi i deszyfruje po rotacji kluczy', () => {
    const old = new FieldCipher([k1]);
    const envelope = old.encrypt(Buffer.from('sekret'), 'totp:u1');
    const rotated = new FieldCipher([k2, k1]);
    expect(rotated.decrypt(envelope, 'totp:u1').toString()).toBe('sekret');
    expect(rotated.keyIdOf(envelope)).toBe('k1');
    expect(rotated.keyIdOf(rotated.encrypt(Buffer.from('x'), 'a'))).toBe('k2');
    expect(rotated.activeKeyId).toBe('k2');
  });

  it('odrzuca inny kontekst, nieznany klucz, zmodyfikowany szyfrogram i złą wersję', () => {
    const cipher = new FieldCipher([k1]);
    const envelope = cipher.encrypt(Buffer.from('sekret'), 'totp:u1');
    expect(() => cipher.decrypt(envelope, 'totp:u2')).toThrow();
    expect(() => new FieldCipher([k2]).decrypt(envelope, 'totp:u1')).toThrow(
      'Brak klucza szyfrowania k1',
    );
    const tampered = Buffer.from(envelope);
    tampered[tampered.length - 1] = (tampered.at(-1) ?? 0) ^ 1;
    expect(() => cipher.decrypt(tampered, 'totp:u1')).toThrow();
    const wrongVersion = Buffer.from(envelope);
    wrongVersion[0] = 9;
    expect(() => cipher.decrypt(wrongVersion, 'totp:u1')).toThrow('Nieznana wersja');
  });

  it('wymaga kluczy 32-bajtowych', () => {
    expect(() => new FieldCipher([])).toThrow('co najmniej jeden');
    expect(() => new FieldCipher([{ id: 'x', key: Buffer.alloc(16) }])).toThrow('32 bajty');
  });

  it('funkcje tokenów', () => {
    expect(sha256('a')).toHaveLength(64);
    expect(randomToken()).toMatch(/^[\w-]{43}$/);
    expect(safeEqual('abc', 'abc')).toBe(true);
    expect(safeEqual('abc', 'abd')).toBe(false);
    expect(safeEqual('abc', 'ab')).toBe(false);
  });
});

describe('Problem Details', () => {
  it('mapuje błąd domenowy z rozszerzeniami', () => {
    const problem = toProblem(
      new DomainError('account_locked', 423, 'Konto zablokowane', 'Spróbuj za 15 minut', {
        retryAfter: 900,
      }),
      '/v1/x',
      'req-1',
    );
    expect(problem).toEqual({
      type: 'https://nexus-one.danaco.pl/problems/account_locked',
      title: 'Konto zablokowane',
      status: 423,
      code: 'account_locked',
      detail: 'Spróbuj za 15 minut',
      retryAfter: 900,
      instance: '/v1/x',
      traceId: 'req-1',
    });
    expect(toProblem(new DomainError('x', 409, 'Konflikt'), '/', undefined)).not.toHaveProperty(
      'detail',
    );
  });

  it('mapuje wyjątki HTTP, błędy walidacji i nieznane błędy', () => {
    expect(toProblem(new NotFoundException(), '/a', 'r').code).toBe('not_found');
    const validation = toProblem(
      new HttpException({ message: ['email: Invalid email'], error: 'Bad Request' }, 400),
      '/a',
      'r',
    );
    expect(validation.code).toBe('validation_failed');
    expect(validation.errors).toEqual(['email: Invalid email']);
    expect(toProblem(new HttpException('Teapot', 418), '/a', 'r').code).toBe('http_error');
    expect(toProblem(new HttpException({ message: 'x' }, 400), '/a', 'r').code).toBe('bad_request');
    const internal = toProblem(new Error('db down'), '/a', 'r');
    expect(internal).toMatchObject({ status: 500, code: 'internal_error' });
    expect(JSON.stringify(internal)).not.toContain('db down');
  });
});

describe('logger', () => {
  it('pisze JSON z maskowaniem sekretów i przyjmuje logi frameworka', () => {
    const lines: string[] = [];
    const logger = createLogger('trace', { write: (line: string) => void lines.push(line) });
    logger.info(
      {
        body: { password: 'tajne', email: 'a@b.pl' },
        req: { headers: { authorization: 'Bearer x' } },
      },
      'żądanie',
    );
    const adapter = new PinoNestLogger(logger);
    adapter.log('start', 'App');
    adapter.error('błąd', 'stos', 'App');
    adapter.warn('uwaga', 'App');
    adapter.debug('szczegóły', 'App');
    adapter.verbose('ślad', 'App');
    const entries = lines.map((line) => JSON.parse(line) as Record<string, unknown>);
    expect(entries[0]).toMatchObject({
      service: 'nexus-account',
      msg: 'żądanie',
      body: { password: '[ukryte]', email: 'a@b.pl' },
    });
    expect(JSON.stringify(entries[0])).not.toContain('Bearer x');
    expect(entries.slice(1).map((entry) => entry.level)).toEqual([30, 50, 40, 20, 10]);
    expect(entries[2]).toMatchObject({ context: 'App', trace: 'stos' });
    expect(createLogger('info').level).toBe('info');
  });
});

describe('aplikacja', () => {
  let testApp: TestApp;
  beforeAll(async () => {
    testApp = await startTestApp();
  });
  afterAll(async () => {
    await testApp.close();
  });

  it('odpowiada na sondy liveness i readiness z nagłówkami bezpieczeństwa', async () => {
    const live = await testApp.app.inject({ method: 'GET', url: '/health/live' });
    expect(live.statusCode).toBe(200);
    expect(live.json()).toEqual({ status: 'ok' });
    expect(live.headers['strict-transport-security']).toContain('max-age=63072000');
    expect(live.headers['content-security-policy']).toContain("default-src 'none'");
    expect(live.headers['x-content-type-options']).toBe('nosniff');
    const ready = await testApp.app.inject({
      method: 'GET',
      url: '/health/ready',
      headers: { 'x-request-id': 'abc12345-trace' },
    });
    expect(ready.statusCode).toBe(200);
  });

  it('zwraca Problem Details dla nieznanej ścieżki z identyfikatorem żądania', async () => {
    const response = await testApp.app.inject({
      method: 'GET',
      url: '/nie-ma',
      headers: { 'x-request-id': 'abc12345-trace' },
    });
    expect(response.statusCode).toBe(404);
    expect(response.headers['content-type']).toContain('application/problem+json');
    expect(response.json()).toMatchObject({
      code: 'not_found',
      instance: '/nie-ma',
      traceId: 'abc12345-trace',
    });
  });

  it('generuje OpenAPI 3.1 ze schematami JSON Schema 2020-12', () => {
    const document = buildOpenApiDocument(testApp.app);
    expect(document.openapi).toBe('3.1.0');
    const live = document.paths['/health/live']?.get;
    expect(live?.operationId).toBe('Health_live');
    // Konwerter zod (draft 2020-12) daje additionalProperties: false; @nestjs/swagger zapisuje const jako równoważny enum.
    expect(JSON.stringify(live?.responses)).toContain('"enum":["ok"]');
    expect(JSON.stringify(live?.responses)).toContain('"additionalProperties":false');
  });
});
