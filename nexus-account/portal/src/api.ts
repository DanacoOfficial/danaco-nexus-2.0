import { createAccountClient, type AccountClient } from '@nexus/account-api-client';

/**
 * Warstwa HTTP portalu. Access token żyje wyłącznie w pamięci (znika po zamknięciu karty),
 * refresh token — w ciasteczku `__Host-` HttpOnly ustawianym przez API; odświeżenie wymaga
 * nagłówka CSRF równego czytelnemu ciasteczku `__Host-nexus_csrf` (double submit).
 */
export const PORTAL_HEADERS = { 'x-nexus-client': 'portal' } as const;
const CSRF_COOKIE = '__Host-nexus_csrf';

export interface ProblemDetails {
  readonly status: number;
  readonly code: string;
  readonly title?: string;
  readonly detail?: string;
  readonly retryAfter?: number;
}

export class ApiError extends Error {
  constructor(readonly problem: ProblemDetails) {
    super(problem.detail ?? problem.code);
  }
}

export function csrfToken(cookies = document.cookie): string | undefined {
  return cookies
    .split(';')
    .map((part) => part.trim().split('='))
    .find(([name]) => name === CSRF_COOKIE)?.[1];
}

export interface TokenStore {
  get(): string | undefined;
  set(token: string | undefined): void;
}

export function memoryTokenStore(): TokenStore {
  let token: string | undefined;
  return {
    get: () => token,
    set: (next) => {
      token = next;
    },
  };
}

/**
 * Klient z dołączaniem tokenu i jednorazową próbą odświeżenia po 401. Równoległe 401 czekają
 * na jedno odświeżenie — rotacja refresh tokenu nie może wystąpić dwa razy dla tej samej wartości.
 */
export function createApi(
  tokens: TokenStore,
  baseUrl = window.location.origin,
  fetchImpl: typeof fetch = (input, init) => fetch(input, init),
) {
  let refreshing: Promise<boolean> | undefined;

  const refresh = (): Promise<boolean> => {
    refreshing ??= (async () => {
      const csrf = csrfToken();
      const response = await fetchImpl(`${baseUrl}/v1/auth/token/refresh`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          ...PORTAL_HEADERS,
          'content-type': 'application/json',
          ...(csrf === undefined ? {} : { 'x-csrf-token': csrf }),
        },
        body: '{}',
      });
      if (!response.ok) {
        tokens.set(undefined);
        return false;
      }
      tokens.set(((await response.json()) as { accessToken: string }).accessToken);
      return true;
    })().finally(() => {
      refreshing = undefined;
    });
    return refreshing;
  };

  const authorizedFetch: typeof fetch = async (input, init) => {
    // Ścieżki względne (`/v1/...`) względem adresu API; wzorzec żądania klonowany przy każdej próbie,
    // bo treść wysłanego żądania jest zużyta i ponowienie po odświeżeniu tokenu potrzebuje kopii.
    const target =
      typeof input === 'string' && input.startsWith('/') ? new URL(input, baseUrl) : input;
    const template = new Request(target, { ...init, credentials: 'include' });
    const send = () => {
      const request = template.clone();
      const token = tokens.get();
      if (token !== undefined) request.headers.set('authorization', `Bearer ${token}`);
      for (const [name, value] of Object.entries(PORTAL_HEADERS)) request.headers.set(name, value);
      return fetchImpl(request);
    };
    const bodyReusable = !(init?.body instanceof ReadableStream);
    const response = await send();
    if (response.status !== 401 || tokens.get() === undefined || !bodyReusable) return response;
    // Odświeżenie tylko przy wygasłym tokenie — 401 za błędne hasło w dialogu nie rotuje sesji.
    const problem = (await response
      .clone()
      .json()
      .catch(() => ({}))) as Partial<ProblemDetails>;
    if (problem.code !== 'invalid_token') return response;
    return (await refresh()) ? send() : response;
  };

  const client: AccountClient = createAccountClient({ baseUrl, fetch: authorizedFetch });
  return {
    client,
    refresh,
    fetch: authorizedFetch,
    setToken: (token: string | undefined) => tokens.set(token),
  };
}

export type Api = ReturnType<typeof createApi>;

/** Odpowiedź surowego `fetch` (pliki binarne): błąd zamieniany na wyjątek z Problem Details. */
export async function ensureOk(response: Response): Promise<Response> {
  if (response.ok) return response;
  const problem = (await response.json().catch(() => ({}))) as Partial<ProblemDetails>;
  throw new ApiError({ status: response.status, code: problem.code ?? 'unexpected_error' });
}

/** Wynik wywołania klienta: dane albo wyjątek z Problem Details (RFC 9457). */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await call;
  if (error !== undefined || !response.ok) {
    const problem = (error ?? {}) as Partial<ProblemDetails>;
    throw new ApiError({
      status: problem.status ?? response.status,
      code: problem.code ?? 'unexpected_error',
      ...(problem.detail === undefined ? {} : { detail: problem.detail }),
      ...(problem.retryAfter === undefined ? {} : { retryAfter: problem.retryAfter }),
    });
  }
  return data as T;
}
