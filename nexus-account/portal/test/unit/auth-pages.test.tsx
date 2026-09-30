import { describe, expect, it, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PROFILE, TOKENS, fakeApi, renderPortal } from './fake-api.tsx';

const webauthn = vi.hoisted(() => ({
  startAuthentication: vi.fn(async () => ({
    id: 'cred',
    rawId: 'cred',
    type: 'public-key',
    response: {},
  })),
  startRegistration: vi.fn(async () => ({
    id: 'cred',
    rawId: 'cred',
    type: 'public-key',
    response: {},
  })),
}));
vi.mock('@simplewebauthn/browser', () => webauthn);

const PROVIDERS = { 'GET /v1/auth/oauth/providers': { body: { providers: ['google', 'github'] } } };

describe('logowanie', () => {
  it('loguje hasłem, pokazuje dostawców i przechodzi do profilu', async () => {
    const { api, requests } = fakeApi({
      ...PROVIDERS,
      'POST /v1/auth/login': { body: { mfaRequired: false, tokens: TOKENS } },
      'GET /v1/me': { body: PROFILE },
    });
    renderPortal(api, '/login');
    expect(await screen.findByRole('link', { name: 'Google' })).toHaveAttribute(
      'href',
      '/v1/auth/oauth/google/start',
    );
    await userEvent.type(screen.getByLabelText('E-mail lub nazwa użytkownika'), 'anna@nexus.test');
    await userEvent.type(screen.getByLabelText('Hasło'), 'Dluga-fraza-hasla');
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj' }));
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    const login = requests.find((request) => request.path === '/v1/auth/login');
    expect(login?.body).toMatchObject({
      identifier: 'anna@nexus.test',
      device: { platform: 'web' },
    });
    expect(login?.headers.get('x-nexus-client')).toBe('portal');
  });

  it('pokazuje błąd logowania i wymaga drugiego składnika z przełączaniem metod', async () => {
    let attempt = 0;
    const { api, requests } = fakeApi({
      'GET /v1/auth/oauth/providers': { body: { providers: [] } },
      'POST /v1/auth/login': () =>
        attempt++ === 0
          ? { status: 401, body: { status: 401, code: 'invalid_credentials' } }
          : {
              body: {
                mfaRequired: true,
                challengeId: 'challenge-1234567890',
                methods: ['totp', 'passkey', 'recovery'],
              },
            },
      'POST /v1/auth/mfa/recovery': { body: TOKENS },
      'POST /v1/auth/mfa/totp': { status: 401, body: { status: 401, code: 'invalid_mfa_code' } },
      'POST /v1/auth/mfa/passkey/options': { body: { challenge: 'abc' } },
      'POST /v1/auth/mfa/passkey': { body: TOKENS },
      'GET /v1/me': { body: PROFILE },
    });
    renderPortal(api, '/login');
    await userEvent.type(screen.getByLabelText('E-mail lub nazwa użytkownika'), 'anna');
    await userEvent.type(screen.getByLabelText('Hasło'), 'zle');
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Nieprawidłowy login lub hasło.');
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj' }));

    expect(await screen.findByRole('heading', { name: 'Potwierdź tożsamość' })).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Kod z aplikacji uwierzytelniającej'), '000000');
    await userEvent.click(screen.getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Nieprawidłowy kod.');
    await userEvent.click(screen.getByRole('button', { name: 'Użyj kodu zapasowego' }));
    await userEvent.type(screen.getByLabelText('Kod zapasowy'), 'ABCDE-FGHJK');
    await userEvent.click(screen.getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    expect(requests.find((request) => request.path === '/v1/auth/mfa/recovery')?.body).toEqual({
      challengeId: 'challenge-1234567890',
      code: 'ABCDE-FGHJK',
    });
  });

  it('drugi składnik kluczem dostępu i powrót do logowania bez stanu wyzwania', async () => {
    const { api } = fakeApi({
      'POST /v1/auth/mfa/passkey/options': { body: { challenge: 'abc' } },
      'POST /v1/auth/mfa/passkey': { body: TOKENS },
      'GET /v1/me': { body: PROFILE },
      ...PROVIDERS,
    });
    renderPortal(api, '/mfa', { challengeId: 'challenge-1234567890', methods: ['passkey'] });
    await userEvent.click(await screen.findByRole('button', { name: 'Użyj klucza dostępu' }));
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    expect(webauthn.startAuthentication).toHaveBeenCalled();
  });

  it('bez stanu wyzwania MFA wraca do logowania', async () => {
    const { api } = fakeApi(PROVIDERS);
    renderPortal(api, '/mfa');
    expect(await screen.findByRole('heading', { name: 'Zaloguj się' })).toBeInTheDocument();
  });

  it('logowanie kluczem dostępu i kontem firmowym', async () => {
    const assign = vi.fn();
    vi.stubGlobal('location', { ...window.location, assign });
    let discovered = 0;
    const { api } = fakeApi({
      ...PROVIDERS,
      'POST /v1/auth/passkey/options': {
        body: { ceremonyId: 'ceremony-1234567890', options: { challenge: 'x' } },
      },
      'POST /v1/auth/passkey': { body: TOKENS },
      'POST /v1/auth/sso/discover': () => ({
        body: { connection: discovered++ === 0 ? null : { connectionId: 'c-1', protocol: 'saml' } },
      }),
      'GET /v1/me': { body: PROFILE },
    });
    renderPortal(api, '/login');
    await userEvent.type(screen.getByLabelText('Służbowy adres e-mail'), 'jan@firma.test');
    await userEvent.click(screen.getByRole('button', { name: 'Kontem firmowym' }));
    expect(
      await screen.findByText('Dla tej domeny nie skonfigurowano logowania firmowego'),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Kontem firmowym' }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith('/v1/auth/sso/c-1/start'));
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj kluczem dostępu' }));
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});

describe('rejestracja i linki z e-maili', () => {
  it('zakłada konto z opcjonalną nazwą użytkownika', async () => {
    const { api, requests } = fakeApi({
      'POST /v1/auth/register': { status: 202, body: { status: 'accepted' } },
    });
    renderPortal(api, '/register');
    await userEvent.type(screen.getByLabelText('Adres e-mail'), ' nowa@nexus.test ');
    await userEvent.type(screen.getByLabelText('Imię lub pseudonim'), 'Nowa');
    await userEvent.type(screen.getByLabelText('Nazwa użytkownika (opcjonalnie)'), 'nowa');
    await userEvent.type(screen.getByLabelText('Hasło'), 'Dluga-fraza-hasla');
    await userEvent.click(screen.getByRole('button', { name: 'Załóż konto' }));
    expect(await screen.findByText('Sprawdź skrzynkę')).toBeInTheDocument();
    expect(requests[0]?.body).toEqual({
      email: 'nowa@nexus.test',
      displayName: 'Nowa',
      username: 'nowa',
      password: 'Dluga-fraza-hasla',
      locale: 'pl',
    });
  });

  it('pokazuje błąd rejestracji', async () => {
    const { api } = fakeApi({
      'POST /v1/auth/register': { status: 400, body: { status: 400, code: 'password_breached' } },
    });
    renderPortal(api, '/register');
    await userEvent.type(screen.getByLabelText('Adres e-mail'), 'a@nexus.test');
    await userEvent.type(screen.getByLabelText('Imię lub pseudonim'), 'A');
    await userEvent.type(screen.getByLabelText('Hasło'), 'password1234');
    await userEvent.click(screen.getByRole('button', { name: 'Załóż konto' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('publicznych wyciekach');
  });

  it('potwierdza adres tokenem z fragmentu i obsługuje link nieważny lub bez tokenu', async () => {
    const ok = fakeApi({ 'POST /v1/auth/verify-email': { status: 204 } });
    const { unmount } = renderPortal(ok.api, '/verify-email#token=abcdefghijklmnopqrstuvwxyz');
    expect(
      await screen.findByText('Adres potwierdzony. Możesz się zalogować.'),
    ).toBeInTheDocument();
    expect(ok.requests[0]?.body).toEqual({ token: 'abcdefghijklmnopqrstuvwxyz' });
    unmount();
    const failed = fakeApi({
      'POST /v1/auth/verify-email': { status: 400, body: { code: 'invalid_email_token' } },
    });
    const second = renderPortal(failed.api, '/verify-email#token=abcdefghijklmnopqrstuvwxyz');
    expect(await screen.findByText('Link wygasł lub został już użyty.')).toBeInTheDocument();
    second.unmount();
    renderPortal(fakeApi({}).api, '/verify-email');
    expect(await screen.findByText('Link wygasł lub został już użyty.')).toBeInTheDocument();
  });

  it('reset hasła: prośba o link i ustawienie nowego hasła', async () => {
    const { api, requests } = fakeApi({
      ...PROVIDERS,
      'POST /v1/auth/password/forgot': { status: 202, body: { status: 'accepted' } },
      'POST /v1/auth/password/reset': { status: 204 },
    });
    const { unmount } = renderPortal(api, '/forgot-password');
    await userEvent.type(screen.getByLabelText('Adres e-mail'), 'anna@nexus.test');
    await userEvent.click(screen.getByRole('button', { name: 'Wyślij link' }));
    expect(await screen.findByText(/wysłaliśmy link/)).toBeInTheDocument();
    unmount();
    renderPortal(api, '/reset-password#token=abcdefghijklmnopqrstuvwxyz');
    await userEvent.type(screen.getByLabelText('Nowe hasło'), 'Nowa-dluga-fraza');
    await userEvent.click(screen.getByRole('button', { name: 'Ustaw hasło' }));
    expect(await screen.findByText(/Hasło zmienione/)).toBeInTheDocument();
    expect(requests.at(-1)?.body).toEqual({
      token: 'abcdefghijklmnopqrstuvwxyz',
      password: 'Nowa-dluga-fraza',
    });
  });

  it('powrót z logowania zewnętrznego: wymiana kodu, błąd dostawcy i brak kodu', async () => {
    const ok = fakeApi({
      'POST /v1/auth/oauth/exchange': { body: { mfaRequired: false, tokens: TOKENS } },
      'GET /v1/me': { body: PROFILE },
    });
    const first = renderPortal(ok.api, '/oauth/complete#code=abcdefghijklmnopqrstuvwxyz');
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    first.unmount();
    const second = renderPortal(fakeApi({}).api, '/oauth/complete#error=oauth_link_required');
    expect(await screen.findByText(/Konto z tym adresem już istnieje/)).toBeInTheDocument();
    second.unmount();
    const third = renderPortal(fakeApi({}).api, '/oauth/complete');
    expect(await screen.findByText('Logowanie u dostawcy nie powiodło się.')).toBeInTheDocument();
    third.unmount();
    const failing = fakeApi({
      'POST /v1/auth/oauth/exchange': { status: 403, body: { code: 'account_disabled' } },
    });
    renderPortal(failing.api, '/oauth/complete#code=abcdefghijklmnopqrstuvwxyz');
    expect(await screen.findByText('Konto jest wyłączone.')).toBeInTheDocument();
  });
});
