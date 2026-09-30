import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router';
import { Portal } from '../../src/app.tsx';
import { PROFILE, TOKENS, fakeApi, renderPortal, signedInRoutes } from './fake-api.tsx';

const ID = '00000000-0000-4000-8000-0000000000aa';
const LIMITS = {
  cloudStorageBytes: 1,
  cloudMaxFileBytes: 1,
  assistantMonthlyTokens: 1,
  devices: 1,
  fileVersionsRetentionDays: 1,
};

describe('profil — przypadki brzegowe', () => {
  it('awatar niedostępny w Cloud, zapis bez nazwy użytkownika i wgranie pliku bez typu', async () => {
    const { api, requests } = signedInRoutes({
      'GET /v1/me': { body: { ...PROFILE, hasAvatar: true } },
      'GET /v1/me/avatar': { status: 502, body: { code: 'cloud_unavailable' } },
      'PATCH /v1/me': { body: PROFILE },
      'PUT /v1/me/avatar': { status: 204 },
    });
    renderPortal(api, '/');
    await userEvent.click(await screen.findByRole('button', { name: 'Zapisz' }));
    await waitFor(() =>
      expect(requests.find((request) => request.method === 'PATCH')?.body).toEqual({
        displayName: 'Anna Test',
        locale: 'pl',
      }),
    );
    const input = screen.getByLabelText('Zmień awatar');
    fireEvent.change(input, { target: { files: [] } });
    fireEvent.change(input, { target: { files: [new File(['x'], 'awatar')] } });
    await waitFor(() =>
      expect(
        requests.find((request) => request.method === 'PUT')?.headers.get('content-type'),
      ).toBe('application/octet-stream'),
    );
    expect(screen.getByRole('img', { name: 'Anna Test' })).toBeInTheDocument();
  });
});

describe('widoki w trybie StrictMode i warianty danych', () => {
  it('jednorazowe akcje linków nie wykonują się dwa razy (podwójny efekt StrictMode)', async () => {
    const { api, requests } = fakeApi({
      'POST /v1/auth/oauth/exchange': {
        body: { mfaRequired: true, challengeId: 'challenge-1234567890', methods: ['totp'] },
      },
      'POST /v1/auth/verify-email': { status: 204 },
    });
    const view = render(
      <StrictMode>
        <MemoryRouter initialEntries={['/oauth/complete#code=abcdefghijklmnopqrstuvwxyz']}>
          <Portal api={api} locale="pl" />
        </MemoryRouter>
      </StrictMode>,
    );
    expect(await screen.findByRole('heading', { name: 'Potwierdź tożsamość' })).toBeInTheDocument();
    view.unmount();
    render(
      <StrictMode>
        <MemoryRouter initialEntries={['/verify-email#token=abcdefghijklmnopqrstuvwxyz']}>
          <Portal api={api} locale="pl" />
        </MemoryRouter>
      </StrictMode>,
    );
    expect(
      await screen.findByText('Adres potwierdzony. Możesz się zalogować.'),
    ).toBeInTheDocument();
    expect(requests.filter((request) => request.path === '/v1/auth/oauth/exchange')).toHaveLength(
      1,
    );
    expect(requests.filter((request) => request.path === '/v1/auth/verify-email')).toHaveLength(1);
  });

  it('reset hasła bez tokenu w adresie zgłasza błąd serwera', async () => {
    const { api, requests } = fakeApi({
      'POST /v1/auth/password/reset': { status: 400, body: { code: 'invalid_email_token' } },
    });
    renderPortal(api, '/reset-password');
    await userEvent.type(screen.getByLabelText('Nowe hasło'), 'Nowa-dluga-fraza');
    await userEvent.click(screen.getByRole('button', { name: 'Ustaw hasło' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Link wygasł');
    expect(requests[0]?.body).toEqual({ token: '', password: 'Nowa-dluga-fraza' });
  });

  it('wylogowanie bez ciasteczka CSRF po zalogowaniu hasłem', async () => {
    const { api, requests } = fakeApi({
      'GET /v1/auth/oauth/providers': { body: { providers: [] } },
      'POST /v1/auth/login': { body: { mfaRequired: false, tokens: TOKENS } },
      'GET /v1/me': { body: PROFILE },
      'POST /v1/auth/logout': { status: 204 },
    });
    renderPortal(api, '/login');
    await userEvent.type(screen.getByLabelText('E-mail lub nazwa użytkownika'), 'anna');
    await userEvent.type(screen.getByLabelText('Hasło'), 'haslo');
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Wyloguj' }));
    await screen.findByRole('heading', { name: 'Zaloguj się' });
    expect(
      requests.find((request) => request.path === '/v1/auth/logout')?.headers.get('x-csrf-token'),
    ).toBeNull();
  });

  it('plan płatny z portalem płatności, urządzenie bez wersji, klucze bez kopii i połączenie OIDC', async () => {
    const { api } = signedInRoutes({
      'GET /v1/me/subscription': {
        body: {
          plan: 'plus',
          status: 'active',
          currentPeriodEnd: null,
          limits: LIMITS,
          billingEnabled: true,
          manageable: true,
        },
      },
      'GET /v1/me/sessions': { body: { items: [] } },
      'GET /v1/me/devices': {
        body: {
          items: [
            {
              id: ID,
              name: 'Tablet',
              platform: 'web',
              clientVersion: null,
              lastSeenAt: '2026-09-02T10:00:00.000Z',
              createdAt: '2026-09-01T10:00:00.000Z',
            },
          ],
        },
      },
      'GET /v1/me/passkeys': {
        body: {
          items: [
            {
              id: ID,
              name: 'Klucz USB',
              backupEligible: false,
              backupState: false,
              createdAt: '2026-09-01T10:00:00.000Z',
              lastUsedAt: '2026-09-03T10:00:00.000Z',
            },
          ],
        },
      },
      'GET /v1/me/security-events': { body: { items: [], nextBefore: null } },
      [`GET /v1/organizations/${ID}`]: {
        body: {
          id: ID,
          slug: 'f',
          name: 'Firma',
          role: 'admin',
          domain: null,
          domainVerified: false,
          domainVerificationRecord: null,
        },
      },
      [`GET /v1/organizations/${ID}/members`]: { body: { items: [] } },
      [`GET /v1/organizations/${ID}/sso`]: {
        body: { items: [{ id: ID, protocol: 'oidc', enabled: false }] },
      },
    });
    const subscription = renderPortal(api, '/subscription');
    expect(
      await screen.findByRole('button', { name: 'Zarządzaj płatnościami' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Przejdź na/ })).not.toBeInTheDocument();
    subscription.unmount();
    const sessions = renderPortal(api, '/sessions');
    expect(await screen.findByText(/^web ·/)).toBeInTheDocument();
    sessions.unmount();
    const security = renderPortal(api, '/security');
    expect(await screen.findByText('Klucz USB')).toBeInTheDocument();
    expect(screen.queryByText('synchronizowany')).not.toBeInTheDocument();
    security.unmount();
    renderPortal(api, `/organizations/${ID}`);
    expect(
      await screen.findByText('Logowanie firmowe wymaga potwierdzonej domeny.'),
    ).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Metadane SP' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'SAML 2.0' }));
    expect(screen.getByRole('button', { name: 'SAML 2.0' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    await userEvent.click(screen.getByRole('button', { name: 'OIDC' }));
    expect(screen.getByLabelText('Adres wydawcy (issuer)')).toBeInTheDocument();
  });

  it('kody błędów akcji: usunięcie klucza z błędnym hasłem i anulowanie dialogu usuwania konta', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const { api } = signedInRoutes({
      'GET /v1/me/passkeys': {
        body: {
          items: [
            {
              id: ID,
              name: 'Laptop',
              backupEligible: true,
              backupState: true,
              createdAt: '2026-09-01T10:00:00.000Z',
              lastUsedAt: null,
            },
          ],
        },
      },
      'GET /v1/me/security-events': { body: { items: [], nextBefore: null } },
      [`DELETE /v1/me/passkeys/${ID}`]: { status: 401, body: { code: 'invalid_credentials' } },
      'GET /v1/me/exports': { body: { items: [] } },
    });
    const security = renderPortal(api, '/security');
    await userEvent.click(await screen.findByRole('button', { name: 'Usuń' }));
    await userEvent.click(screen.getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByText('Nieprawidłowy login lub hasło.')).toBeInTheDocument();
    security.unmount();
    renderPortal(api, '/privacy');
    await userEvent.click(await screen.findByRole('button', { name: 'Usuń konto' }));
    await userEvent.click(screen.getByRole('button', { name: 'Anuluj' }));
    await waitFor(() =>
      expect(
        screen
          .getAllByRole('dialog', { hidden: true })
          .some((dialog) => dialog.hasAttribute('open')),
      ).toBe(false),
    );
    errors.mockRestore();
  });
});
