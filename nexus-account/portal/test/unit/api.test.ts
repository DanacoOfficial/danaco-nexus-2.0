import { describe, expect, it, vi } from 'vitest';
import {
  ApiError,
  createApi,
  csrfToken,
  ensureOk,
  memoryTokenStore,
  unwrap,
} from '../../src/api.ts';
import { browserDevice } from '../../src/device.ts';
import { detectLocale, errorMessage } from '../../src/i18n.tsx';
import { pl } from '../../src/messages/pl.ts';
import { formatBytes } from '../../src/components.tsx';

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });

describe('createApi', () => {
  it('dołącza token i nagłówek portalu, a po 401 odświeża token raz dla równoległych żądań', async () => {
    document.cookie = '__Host-nexus_csrf=abc; path=/; Secure';
    const tokens = memoryTokenStore();
    tokens.set('stary');
    let refreshes = 0;
    const fetchImpl = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = input instanceof Request ? input : new Request(input, init);
      if (request.url.endsWith('/v1/auth/token/refresh')) {
        refreshes += 1;
        expect(request.headers.get('x-csrf-token')).toBe('abc');
        return json(200, { accessToken: 'nowy' });
      }
      expect(request.headers.get('x-nexus-client')).toBe('portal');
      return request.headers.get('authorization') === 'Bearer nowy'
        ? json(200, { ok: true })
        : json(401, { status: 401, code: 'invalid_token' });
    });
    const api = createApi(tokens, 'https://portal.test', fetchImpl as unknown as typeof fetch);
    const [first, second] = await Promise.all([
      api.fetch('https://portal.test/v1/me'),
      api.fetch('https://portal.test/v1/me/sessions'),
    ]);
    expect([first.status, second.status]).toEqual([200, 200]);
    expect(refreshes).toBe(1);
    expect(tokens.get()).toBe('nowy');
  });

  it('bez tokenu nie odświeża, a nieudane odświeżenie czyści token', async () => {
    const tokens = memoryTokenStore();
    const fetchImpl = vi.fn(async (input: RequestInfo | URL) => {
      const request = input instanceof Request ? input : new Request(input);
      return request.url.endsWith('/refresh')
        ? json(401, {})
        : json(401, { code: 'invalid_token' });
    });
    const api = createApi(tokens, 'https://portal.test', fetchImpl as unknown as typeof fetch);
    expect((await api.fetch('https://portal.test/v1/me')).status).toBe(401);
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    api.setToken('wygasly');
    expect((await api.fetch('https://portal.test/v1/me')).status).toBe(401);
    expect(tokens.get()).toBeUndefined();
    expect(await api.refresh()).toBe(false);
  });

  it('nie ponawia żądania ze strumieniem w treści', async () => {
    const tokens = memoryTokenStore();
    tokens.set('t');
    const fetchImpl = vi.fn(async () => json(401, {}));
    const api = createApi(tokens, 'https://portal.test', fetchImpl as unknown as typeof fetch);
    const response = await api.fetch('https://portal.test/v1/me/avatar', {
      method: 'PUT',
      body: new ReadableStream(),
      duplex: 'half',
    } as RequestInit);
    expect(response.status).toBe(401);
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });
});

describe('obsługa błędów', () => {
  it('unwrap zwraca dane albo rzuca ApiError z Problem Details', async () => {
    await expect(unwrap(Promise.resolve({ data: 1, response: json(200, 1) }))).resolves.toBe(1);
    await expect(
      unwrap(
        Promise.resolve({
          error: { status: 429, code: 'rate_limited', detail: 'x', retryAfter: 5 },
          response: json(429, {}),
        }),
      ),
    ).rejects.toMatchObject({ problem: { status: 429, code: 'rate_limited', retryAfter: 5 } });
    await expect(unwrap(Promise.resolve({ response: json(502, {}) }))).rejects.toMatchObject({
      problem: { status: 502, code: 'unexpected_error' },
    });
  });

  it('ensureOk przepuszcza sukces i odczytuje kod błędu z treści', async () => {
    const ok = json(200, {});
    expect(await ensureOk(ok)).toBe(ok);
    await expect(ensureOk(json(400, { code: 'invalid_image' }))).rejects.toBeInstanceOf(ApiError);
    await expect(ensureOk(new Response('nie json', { status: 500 }))).rejects.toMatchObject({
      problem: { code: 'unexpected_error' },
    });
    expect(new ApiError({ status: 400, code: 'x' }).message).toBe('x');
  });

  it('komunikaty błędów: znany kod i kod nieznany', () => {
    expect(errorMessage(pl, 'invalid_credentials')).toBe('Nieprawidłowy login lub hasło.');
    expect(errorMessage(pl, 'kod_spoza_katalogu')).toBe(pl.errors.unexpected_error);
  });
});

describe('pomocnicze', () => {
  it('odczytuje ciasteczko CSRF z listy ciasteczek', () => {
    expect(csrfToken('a=1; __Host-nexus_csrf=xyz; b=2')).toBe('xyz');
    expect(csrfToken('a=1')).toBeUndefined();
  });

  it('rozpoznaje przeglądarkę i system', () => {
    expect(
      browserDevice('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1').name,
    ).toBe('Safari · iOS');
    expect(
      browserDevice('Mozilla/5.0 (Windows NT 10.0) Chrome/140 Safari/537.36 Edg/140').name,
    ).toBe('Edge · Windows');
    expect(browserDevice('Mozilla/5.0 (X11; Linux x86_64) NexusOne/154 Chrome/154').name).toBe(
      'Nexus One · Linux',
    );
    expect(browserDevice('curl/8').name).toBe('Browser');
  });

  it('wykrywa język i formatuje rozmiary', () => {
    expect(detectLocale(['pl-PL', 'en'])).toBe('pl');
    expect(detectLocale(['de-DE'])).toBe('en');
    expect(detectLocale()).toMatch(/^(pl|en)$/);
    expect(formatBytes(5 * 1024 ** 3, 'en')).toBe('5 GB');
    expect(formatBytes(512, 'en')).toBe('512 B');
    expect(formatBytes(1024 ** 5, 'en')).toBe('1,024 TB');
  });
});
