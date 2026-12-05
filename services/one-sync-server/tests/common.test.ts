// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/common.test.ts
// Responsibility:   Implements common.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it, vi } from 'vitest';
import { HttpException, NotFoundException } from '@nestjs/common';
import { FieldCipher, randomToken } from '../src/common/crypto.js';
import { PinoNestLogger, createLogger } from '../src/common/logger.js';
import { DomainError, ProblemDetailsFilter, toProblem } from '../src/common/problem.js';

describe('FieldCipher', () => {
  const k1 = { id: 'k1', key: Buffer.alloc(32, 1) };
  const k2 = { id: 'k2', key: Buffer.alloc(32, 2) };

  it('szyfruje z danymi powiązanymi i deszyfruje po rotacji kluczy', () => {
    const old = new FieldCipher([k1]);
    const envelope = old.encrypt(Buffer.from('sekret'), 'sync-keystore:u1');
    const rotated = new FieldCipher([k2, k1]);
    expect(rotated.decrypt(envelope, 'sync-keystore:u1').toString()).toBe('sekret');
    expect(rotated.keyIdOf(envelope)).toBe('k1');
    expect(rotated.keyIdOf(rotated.encrypt(Buffer.from('x'), 'a'))).toBe('k2');
    expect(rotated.activeKeyId).toBe('k2');
  });

  it('odrzuca inny kontekst, nieznany klucz, zmodyfikowany szyfrogram i złą wersję', () => {
    const cipher = new FieldCipher([k1]);
    const envelope = cipher.encrypt(Buffer.from('sekret'), 'sync-keystore:u1');
    expect(() => cipher.decrypt(envelope, 'sync-keystore:u2')).toThrow();
    expect(() => new FieldCipher([k2]).decrypt(envelope, 'sync-keystore:u1')).toThrow(
      'Brak klucza szyfrowania k1',
    );
    const tampered = Buffer.from(envelope);
    tampered[tampered.length - 1] = (tampered.at(-1) ?? 0) ^ 1;
    expect(() => cipher.decrypt(tampered, 'sync-keystore:u1')).toThrow();
    const wrongVersion = Buffer.from(envelope);
    wrongVersion[0] = 9;
    expect(() => cipher.decrypt(wrongVersion, 'sync-keystore:u1')).toThrow('Nieznana wersja');
  });

  it('wymaga kluczy 32-bajtowych', () => {
    expect(() => new FieldCipher([])).toThrow('co najmniej jeden');
    expect(() => new FieldCipher([{ id: 'x', key: Buffer.alloc(16) }])).toThrow('32 bajty');
  });

  it('generuje losowe tokeny w base64url', () => {
    expect(randomToken()).toMatch(/^[\w-]{43}$/);
    expect(randomToken(12)).toMatch(/^[\w-]{16}$/);
  });
});

describe('Problem Details', () => {
  it('mapuje błąd domenowy z rozszerzeniami', () => {
    const problem = toProblem(
      new DomainError('rate_limited', 429, 'Too Many Requests', 'Spróbuj za 15 minut', {
        retryAfter: 900,
      }),
      '/v1/x',
      'req-1',
    );
    expect(problem).toEqual({
      type: 'https://nexus-one.danaco.pl/problems/rate_limited',
      title: 'Too Many Requests',
      status: 429,
      code: 'rate_limited',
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
      new HttpException({ message: ['pole: nieprawidłowe'], error: 'Bad Request' }, 400),
      '/a',
      'r',
    );
    expect(validation.code).toBe('validation_failed');
    expect(validation.errors).toEqual(['pole: nieprawidłowe']);
    expect(toProblem(new HttpException('Teapot', 418), '/a', 'r').code).toBe('http_error');
    expect(toProblem(new HttpException({ message: 'x' }, 400), '/a', 'r').code).toBe('bad_request');
    const internal = toProblem(new Error('db down'), '/a', 'r');
    expect(internal).toMatchObject({ status: 500, code: 'internal_error' });
    expect(JSON.stringify(internal)).not.toContain('db down');
  });

  it('filtr loguje błędy 5xx i nie ujawnia szczegółów klientowi', () => {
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
    filter.catch(new Error('połączenie z bazą zerwane'), host as never);
    expect(reply.status).toHaveBeenCalledWith(500);
    expect(JSON.stringify(reply.send.mock.calls[0]?.[0])).not.toContain('połączenie');
    expect(lines[0]).toContain('połączenie z bazą zerwane');
    filter.catch(new NotFoundException(), host as never);
    expect(reply.status).toHaveBeenLastCalledWith(404);
    expect(lines).toHaveLength(1);
  });
});

describe('logger', () => {
  it('pisze JSON z maskowaniem sekretów i przyjmuje logi frameworka', () => {
    const lines: string[] = [];
    const logger = createLogger('trace', { write: (line: string) => void lines.push(line) });
    logger.info(
      {
        body: { secret: 'tajne', email: 'a@b.pl' },
        req: { headers: { authorization: 'Bearer x', 'x-nexus-one-secret': 'wspolny-sekret' } },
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
      service: 'nexus-one-sync-server',
      msg: 'żądanie',
      body: { secret: '[ukryte]', email: 'a@b.pl' },
    });
    expect(JSON.stringify(entries[0])).not.toContain('Bearer x');
    expect(JSON.stringify(entries[0])).not.toContain('wspolny-sekret');
    expect(entries.slice(1).map((entry) => entry.level)).toEqual([30, 50, 40, 20, 10]);
    expect(entries[2]).toMatchObject({ context: 'App', trace: 'stos' });
    expect(createLogger('info').level).toBe('info');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
