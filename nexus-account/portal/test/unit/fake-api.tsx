import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { vi } from 'vitest';
import { createApi, memoryTokenStore } from '../../src/api.ts';
import { Portal } from '../../src/app.tsx';

export const BASE = 'https://portal.test';

export interface RecordedRequest {
  method: string;
  path: string;
  body: unknown;
  headers: Headers;
}

interface Reply {
  status?: number;
  body?: unknown;
  raw?: BodyInit;
}
type Handler = (request: RecordedRequest) => Reply | undefined;

/**
 * Atrapa API Nexus Account dla testów widoków: trasy `METODA /ścieżka` → odpowiedź JSON.
 * Nieobsłużona trasa zwraca 500, żeby brak atrapy był widoczny w teście.
 */
export function fakeApi(routes: Record<string, Handler | Reply>) {
  const requests: RecordedRequest[] = [];
  const fetchImpl = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = input instanceof Request ? input : new Request(input, init);
    const url = new URL(request.url);
    const text = await request.text();
    let body: unknown;
    try {
      body = text === '' ? undefined : JSON.parse(text);
    } catch {
      body = text;
    }
    const recorded = {
      method: request.method,
      path: url.pathname + url.search,
      body,
      headers: request.headers,
    };
    requests.push(recorded);
    const route = routes[`${request.method} ${url.pathname}`];
    const result = typeof route === 'function' ? route(recorded) : route;
    if (result === undefined) {
      return new Response(JSON.stringify({ status: 500, code: 'unexpected_error' }), {
        status: 500,
      });
    }
    if (result.raw !== undefined) return new Response(result.raw, { status: result.status ?? 200 });
    return new Response(result.body === undefined ? null : JSON.stringify(result.body), {
      status: result.status ?? 200,
      headers: { 'content-type': 'application/json' },
    });
  });
  const tokens = memoryTokenStore();
  const api = createApi(tokens, BASE, fetchImpl as unknown as typeof fetch);
  return { api, tokens, requests, fetchImpl };
}

export function renderPortal(api: ReturnType<typeof fakeApi>['api'], path = '/', state?: unknown) {
  return render(
    <MemoryRouter
      initialEntries={[
        {
          pathname: path.split('#')[0] ?? path,
          hash: path.includes('#') ? `#${path.split('#')[1] ?? ''}` : '',
          state,
        },
      ]}
    >
      <Portal api={api} locale="pl" />
    </MemoryRouter>,
  );
}

export const PROFILE = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'anna@nexus.test',
  emailVerified: true,
  username: null,
  displayName: 'Anna Test',
  hasAvatar: false,
  locale: 'pl',
  homeRegion: 'eu-central',
  plan: 'free',
  hasPassword: true,
  mfa: { totp: false, passkeys: 0 },
  deletionScheduledAt: null,
  createdAt: '2026-09-01T10:00:00.000Z',
};

export const TOKENS = {
  accessToken: 'access-token',
  expiresIn: 600,
  tokenType: 'Bearer',
  sessionId: '00000000-0000-4000-8000-000000000010',
};

/** Zalogowana sesja: ciasteczko CSRF + udane odświeżenie tokenu przy starcie portalu. */
export function signedInRoutes(extra: Parameters<typeof fakeApi>[0] = {}) {
  document.cookie = '__Host-nexus_csrf=csrf-token; path=/; Secure';
  return fakeApi({
    'POST /v1/auth/token/refresh': { body: TOKENS },
    'GET /v1/me': { body: PROFILE },
    ...extra,
  });
}
