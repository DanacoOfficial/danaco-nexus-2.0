import type { FastifyInstance } from 'fastify';

/** Trasy potrzebne stronie logowania przeglądarki: logowanie z MFA i wydanie poświadczenia urządzenia. */
export const BROWSER_SIGNIN_PATHS = [
  '/v1/auth/login',
  '/v1/auth/mfa/totp',
  '/v1/auth/mfa/recovery',
  '/v1/me/browser-credentials',
] as const;

/**
 * CORS wyłącznie dla strony `chrome://nexus-signin` (ADR-0023). Pochodzenia `chrome://` nie da się podszyć ze
 * strony internetowej, a odpowiedź nie korzysta z ciasteczek (tokeny w treści), więc zgoda nie rozszerza
 * dostępu żadnej witryny. Pozostałe trasy i pochodzenia nie dostają nagłówków CORS.
 */
export function registerBrowserSigninCors(fastify: FastifyInstance, origin: string): void {
  fastify.addHook('onRequest', async (request, reply) => {
    const path = request.url.split('?')[0] ?? '';
    if (
      request.headers.origin !== origin ||
      !(BROWSER_SIGNIN_PATHS as readonly string[]).includes(path)
    )
      return;
    void reply.header('access-control-allow-origin', origin).header('vary', 'origin');
    if (request.method === 'OPTIONS') {
      await reply
        .header('access-control-allow-methods', 'POST')
        .header('access-control-allow-headers', 'content-type, authorization')
        .header('access-control-max-age', '600')
        .code(204)
        .send();
    }
  });
}
