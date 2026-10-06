import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { createHash } from 'node:crypto';
import { getTableConfig } from 'drizzle-orm/pg-core';
import nodemailer from 'nodemailer';
import { PasswordService } from '../src/auth/password.js';
import * as schema from '../src/database/schema.js';
import { MailService, createMailTransport } from '../src/mail/mail.service.js';
import { startTelemetry } from '../src/telemetry.js';
import { ProblemDetailsFilter } from '../src/common/problem.js';
import { createLogger } from '../src/common/logger.js';
import { HealthController } from '../src/health/health.controller.js';
import { RedisModule } from '../src/redis/redis.module.js';
import { testConfig } from './app.js';

describe('PasswordService — hasła z wycieków', () => {
  const breached = 'Haslo-Z-Wycieku-123';
  const digest = createHash('sha1').update(breached).digest('hex').toUpperCase();
  let server: Server;
  let baseUrl: string;
  let mode: 'ok' | 'padding' | 'error' | 'slow' = 'ok';

  beforeAll(async () => {
    server = createServer((request, response) => {
      if (mode === 'error') {
        response.writeHead(503).end();
        return;
      }
      if (mode === 'slow') return;
      expect(request.url).toBe(`/range/${digest.slice(0, 5)}`);
      expect(request.headers['add-padding']).toBe('true');
      // Tryb `padding`: skrót występuje wyłącznie jako wpis wypełniający (licznik 0) — hasło nie wyciekło.
      const count = mode === 'padding' ? 0 : 42;
      response.end(`0000000000000000000000000000000000A:0\r\n${digest.slice(5)}:${count}\r\n`);
    });
    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
    baseUrl = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  });
  afterAll(() => {
    server.closeAllConnections();
    server.close();
  });

  const service = () => new PasswordService(testConfig({ PWNED_PASSWORDS_URL: baseUrl }));

  it('odrzuca hasło z wycieku i przepuszcza inne z tego samego zakresu', async () => {
    mode = 'ok';
    await expect(service().assertNotBreached(breached)).rejects.toMatchObject({
      code: 'password_breached',
    });
    mode = 'padding';
    await expect(service().assertNotBreached(breached)).resolves.toBeUndefined();
    mode = 'ok';
  });

  it('nie blokuje przy awarii usługi, przekroczeniu czasu ani wyłączeniu', async () => {
    mode = 'error';
    await expect(service().assertNotBreached(breached)).resolves.toBeUndefined();
    mode = 'slow';
    await expect(service().assertNotBreached(breached)).resolves.toBeUndefined();
    await expect(
      new PasswordService(testConfig({ PWNED_PASSWORDS_URL: 'disabled' })).assertNotBreached(
        breached,
      ),
    ).resolves.toBeUndefined();
    await expect(
      new PasswordService(
        testConfig({ PWNED_PASSWORDS_URL: 'http://127.0.0.1:1' }),
      ).assertNotBreached(breached),
    ).resolves.toBeUndefined();
  }, 10_000);

  it('hashuje Argon2id z parametrami OWASP i wykrywa potrzebę ponownego hashowania', async () => {
    const passwords = service();
    const hash = await passwords.hash('Poprawne-Haslo-2026!');
    // Kolejność parametrów w formacie PHC zależy od biblioteki (argon2 0.45 zapisuje m,p,t) — porównujemy wartości.
    const [, algorithm, version, params] = hash.split('$');
    expect([algorithm, version]).toEqual(['argon2id', 'v=19']);
    expect(Object.fromEntries((params ?? '').split(',').map((pair) => pair.split('=')))).toEqual({
      m: '19456',
      t: '2',
      p: '1',
    });
    expect(await passwords.verify(hash, 'Poprawne-Haslo-2026!')).toBe(true);
    expect(passwords.needsRehash(hash)).toBe(false);
    expect(
      passwords.needsRehash('$argon2id$v=19$m=4096,t=3,p=1$c2FsdHNhbHQ$aGFzaGhhc2hoYXNoaGFzaA'),
    ).toBe(true);
  });
});

describe('schemat bazy', () => {
  it('usuwa dane zależne kaskadowo po usunięciu użytkownika, a audyt zachowuje (SET NULL)', () => {
    const policies: Record<string, string> = {};
    for (const table of Object.values(schema)) {
      const config = getTableConfig(table);
      for (const foreignKey of config.foreignKeys) {
        const reference = foreignKey.reference();
        policies[
          `${config.name}.${reference.columns.map((column) => column.name).join(',')}->${getTableConfig(reference.foreignTable).name}`
        ] = String(foreignKey.onDelete);
      }
    }
    expect(policies).toMatchObject({
      'user_identities.user_id->users': 'cascade',
      'sessions.user_id->users': 'cascade',
      'sessions.device_id->devices': 'set null',
      'refresh_tokens.session_id->sessions': 'cascade',
      'audit_events.user_id->users': 'set null',
      'passkeys.user_id->users': 'cascade',
      'organization_members.organization_id->organizations': 'cascade',
      'sso_connections.organization_id->organizations': 'cascade',
      'data_exports.user_id->users': 'cascade',
      'sync_accounts.user_id->users': 'cascade',
      'sync_entities.user_id->users': 'cascade',
      'browser_credentials.session_id->sessions': 'cascade',
      'family_members.user_id->users': 'cascade',
      'family_members.family_id->families': 'cascade',
      'family_invitations.invited_by->users': 'set null',
      'child_settings.user_id->users': 'cascade',
      'organization_browser_policies.organization_id->organizations': 'cascade',
    });
    expect(Object.keys(policies)).toHaveLength(26);
  });
});

describe('MailService', () => {
  it('wysyła szablony w języku użytkownika z linkiem', async () => {
    const transport = nodemailer.createTransport({ jsonTransport: true });
    const send = vi.spyOn(transport, 'sendMail');
    const mail = new MailService(transport, testConfig());
    await mail.send('a@b.pl', 'deletion_scheduled', 'pl', 'https://account.test/');
    await mail.send('a@b.pl', 'deletion_scheduled', 'de', 'https://account.test/');
    await mail.send('a@b.pl', 'reset_password', 'en', 'https://account.test/r');
    expect(send.mock.calls.map(([message]) => message.subject)).toEqual([
      'Konto zostanie usunięte — Nexus One',
      'Konto zostanie usunięte — Nexus One',
      'Password reset — Nexus One',
    ]);
    expect(send.mock.calls[2]?.[0].text).toContain('https://account.test/r');
    expect(send.mock.calls[0]?.[0].from).toBe('Nexus <no-reply@nexus.test>');
    expect(createMailTransport(testConfig())).toBeDefined();
  });
});

describe('telemetria', () => {
  it('jest wyłączona bez kolektora i startuje z adresem OTLP', async () => {
    expect(startTelemetry(testConfig())).toBeUndefined();
    const sdk = startTelemetry(
      testConfig({ OTEL_EXPORTER_OTLP_ENDPOINT: 'http://127.0.0.1:4318' }),
    );
    expect(sdk).toBeDefined();
    await sdk?.shutdown();
  });
});

describe('odporność', () => {
  it('filtr loguje błędy 5xx i nie ujawnia szczegółów', () => {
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
  });

  it('sonda gotowości zgłasza 503, gdy zależność nie odpowiada', async () => {
    const pool = { query: vi.fn().mockRejectedValue(new Error('down')) };
    const redis = { ping: vi.fn().mockResolvedValue('PONG') };
    await expect(new HealthController(pool as never, redis as never).ready()).rejects.toMatchObject(
      { status: 503 },
    );
  });

  it('zamyka połączenie Redis zależnie od stanu', async () => {
    const ready = { status: 'ready', quit: vi.fn(), disconnect: vi.fn() };
    await new RedisModule(ready as never).onApplicationShutdown();
    expect(ready.quit).toHaveBeenCalled();
    const idle = { status: 'wait', quit: vi.fn(), disconnect: vi.fn() };
    await new RedisModule(idle as never).onApplicationShutdown();
    expect(idle.disconnect).toHaveBeenCalled();
  });
});
