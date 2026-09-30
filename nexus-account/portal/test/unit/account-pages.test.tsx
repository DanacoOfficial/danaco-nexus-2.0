import { describe, expect, it, vi } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PROFILE, TOKENS, fakeApi, renderPortal, signedInRoutes } from './fake-api.tsx';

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

const ID = '00000000-0000-4000-8000-0000000000aa';

describe('sesja portalu', () => {
  it('bez ciasteczka CSRF przekierowuje do logowania, a nieudane przywrócenie też', async () => {
    renderPortal(
      fakeApi({ 'GET /v1/auth/oauth/providers': { body: { providers: [] } } }).api,
      '/security',
    );
    expect(await screen.findByRole('heading', { name: 'Zaloguj się' })).toBeInTheDocument();
  });

  it('nieudane przywrócenie sesji prowadzi do logowania; zalogowany nie widzi strony logowania', async () => {
    document.cookie = '__Host-nexus_csrf=x; path=/; Secure';
    const failed = fakeApi({
      'POST /v1/auth/token/refresh': { status: 401, body: {} },
      'GET /v1/auth/oauth/providers': { body: { providers: [] } },
    });
    const first = renderPortal(failed.api, '/');
    expect(await screen.findByRole('heading', { name: 'Zaloguj się' })).toBeInTheDocument();
    first.unmount();
    renderPortal(signedInRoutes().api, '/login');
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
  });

  it('wylogowanie wysyła żądanie z tokenem CSRF i wraca do logowania', async () => {
    const { api, requests } = signedInRoutes({
      'POST /v1/auth/logout': { status: 204 },
      'GET /v1/auth/oauth/providers': { body: { providers: [] } },
    });
    renderPortal(api, '/');
    await userEvent.click(await screen.findByRole('button', { name: 'Wyloguj' }));
    expect(await screen.findByRole('heading', { name: 'Zaloguj się' })).toBeInTheDocument();
    expect(
      requests.find((request) => request.path === '/v1/auth/logout')?.headers.get('x-csrf-token'),
    ).toBe('csrf-token');
  });
});

describe('profil', () => {
  it('zapisuje zmiany, zmienia język interfejsu i obsługuje awatar', async () => {
    const createObjectURL = vi.fn(() => 'blob:avatar');
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() }));
    let hasAvatar = true;
    const { api, requests } = signedInRoutes({
      'GET /v1/me': () => ({ body: { ...PROFILE, hasAvatar, username: 'anna' } }),
      'PATCH /v1/me': (request) => ({ body: { ...PROFILE, ...(request.body as object) } }),
      'GET /v1/me/avatar': { raw: new Blob(['webp']) },
      'PUT /v1/me/avatar': { status: 400, body: { code: 'invalid_image' } },
      'DELETE /v1/me/avatar': () => {
        hasAvatar = false;
        return { status: 204 };
      },
    });
    renderPortal(api, '/');
    const name = await screen.findByLabelText('Nazwa wyświetlana');
    await waitFor(() => expect(name).toHaveValue('Anna Test'));
    await waitFor(() => expect(createObjectURL).toHaveBeenCalled());
    await userEvent.clear(name);
    await userEvent.type(name, 'Anna Nowa');
    await userEvent.selectOptions(screen.getByLabelText('Język'), 'en');
    await userEvent.click(screen.getByRole('button', { name: 'Zapisz' }));
    expect(await screen.findByRole('heading', { name: 'Profile' })).toBeInTheDocument();
    expect(requests.find((request) => request.method === 'PATCH')?.body).toEqual({
      displayName: 'Anna Nowa',
      locale: 'en',
      username: 'anna',
    });

    await userEvent.upload(
      screen.getByLabelText('Change avatar'),
      new File(['x'], 'a.png', { type: 'image/png' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent('not a supported image');
    await userEvent.click(screen.getByRole('button', { name: 'Remove avatar' }));
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Remove avatar' })).not.toBeInTheDocument(),
    );
    vi.unstubAllGlobals();
  });

  it('pokazuje błąd wczytywania z ponowieniem i niepotwierdzony adres', async () => {
    let calls = 0;
    const { api } = signedInRoutes({
      'GET /v1/me': () =>
        calls++ === 0
          ? { status: 503, body: { code: 'unexpected_error' } }
          : { body: { ...PROFILE, emailVerified: false } },
    });
    renderPortal(api, '/');
    await userEvent.click(await screen.findByRole('button', { name: 'Spróbuj ponownie' }));
    expect(await screen.findByText('niepotwierdzony')).toBeInTheDocument();
  });
});

describe('bezpieczeństwo', () => {
  it('zmiana hasła, włączenie TOTP z kodami zapasowymi i zdarzenia z paginacją', async () => {
    let totp = false;
    let page = 0;
    const { api } = signedInRoutes({
      'GET /v1/me': () => ({ body: { ...PROFILE, mfa: { totp, passkeys: 0 } } }),
      'PUT /v1/me/password': { status: 204 },
      'POST /v1/me/totp': {
        status: 201,
        body: { secret: 'JBSWY3DPEHPK3PXP', otpauthUri: 'otpauth://totp/Nexus%20One:anna' },
      },
      'POST /v1/me/totp/confirm': () => {
        totp = true;
        return { body: { recoveryCodes: ['AAAAA-BBBBB', 'CCCCC-DDDDD'] } };
      },
      'POST /v1/me/recovery-codes': { body: { recoveryCodes: ['EEEEE-FFFFF'] } },
      'DELETE /v1/me/totp': () => {
        totp = false;
        return { status: 204 };
      },
      'GET /v1/me/passkeys': { body: { items: [] } },
      'GET /v1/me/security-events': () => ({
        body:
          page++ === 0
            ? {
                items: [
                  {
                    id: ID,
                    type: 'login.succeeded',
                    ip: '10.0.0.1',
                    userAgent: null,
                    createdAt: '2026-09-01T10:00:00.000Z',
                  },
                ],
                nextBefore: '2026-09-01T10:00:00.000Z',
              }
            : {
                items: [
                  {
                    id: '00000000-0000-4000-8000-0000000000ab',
                    type: 'custom.event',
                    ip: null,
                    userAgent: null,
                    createdAt: '2026-08-01T10:00:00.000Z',
                  },
                ],
                nextBefore: null,
              },
      }),
    });
    renderPortal(api, '/security');
    await userEvent.type(await screen.findByLabelText('Obecne hasło'), 'stare-haslo');
    await userEvent.type(screen.getByLabelText('Nowe hasło'), 'Nowa-dluga-fraza');
    await userEvent.click(screen.getByRole('button', { name: 'Zmień hasło' }));
    expect(await screen.findByText(/Hasło zmienione/)).toBeInTheDocument();

    expect(await screen.findByText('Logowanie')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Pokaż starsze' }));
    expect(await screen.findByText('custom.event')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Włącz' }));
    expect(await screen.findByText('JBSWY3DPEHPK3PXP')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Kod z aplikacji'), '123456');
    await userEvent.click(screen.getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByText('AAAAA-BBBBB')).toBeInTheDocument();

    await userEvent.click(await screen.findByRole('button', { name: 'Wygeneruj nowe kody' }));
    const dialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.type(within(dialog as HTMLElement).getByLabelText('Potwierdź hasłem'), 'haslo');
    await userEvent.click(within(dialog as HTMLElement).getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByText('EEEEE-FFFFF')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Wyłącz' }));
    const disableDialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.click(
      within(disableDialog as HTMLElement).getByRole('button', { name: 'Potwierdź' }),
    );
    expect(await screen.findByRole('button', { name: 'Włącz' })).toBeInTheDocument();
  });

  it('konto bez hasła, klucze dostępu: dodanie, zmiana nazwy, usunięcie i anulowanie dialogu', async () => {
    let passkeys = [
      {
        id: ID,
        name: 'Laptop',
        backupEligible: true,
        backupState: true,
        createdAt: '2026-09-01T10:00:00.000Z',
        lastUsedAt: null,
      },
    ];
    const { api, requests } = signedInRoutes({
      'GET /v1/me': { body: { ...PROFILE, hasPassword: false } },
      'GET /v1/me/passkeys': () => ({ body: { items: passkeys } }),
      'POST /v1/me/passkeys/options': { body: { challenge: 'x' } },
      'POST /v1/me/passkeys': { status: 201, body: passkeys[0] },
      [`PATCH /v1/me/passkeys/${ID}`]: { status: 204 },
      [`DELETE /v1/me/passkeys/${ID}`]: () => {
        passkeys = [];
        return { status: 204 };
      },
      'GET /v1/me/security-events': { body: { items: [], nextBefore: null } },
    });
    renderPortal(api, '/security');
    expect(await screen.findByText(/nie ma hasła/)).toBeInTheDocument();
    expect(await screen.findByText('synchronizowany')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Dodaj klucz dostępu' }));
    await waitFor(() => expect(webauthn.startRegistration).toHaveBeenCalled());

    await userEvent.click(screen.getByRole('button', { name: 'Zmień nazwę' }));
    const renameDialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    const input = within(renameDialog as HTMLElement).getByLabelText('Nazwa klucza');
    await userEvent.clear(input);
    await userEvent.type(input, 'Telefon');
    await userEvent.click(
      within(renameDialog as HTMLElement).getByRole('button', { name: 'Zapisz' }),
    );
    await waitFor(() =>
      expect(requests.find((request) => request.method === 'PATCH')?.body).toEqual({
        name: 'Telefon',
      }),
    );

    await userEvent.click(screen.getByRole('button', { name: 'Usuń' }));
    const cancelDialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.click(
      within(cancelDialog as HTMLElement).getByRole('button', { name: 'Anuluj' }),
    );
    await userEvent.click(screen.getByRole('button', { name: 'Usuń' }));
    const removeDialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.click(
      within(removeDialog as HTMLElement).getByRole('button', { name: 'Potwierdź' }),
    );
    expect(await screen.findByText('Brak kluczy dostępu')).toBeInTheDocument();
  });
});

describe('sesje, subskrypcja, prywatność, organizacje', () => {
  const SESSION = (current: boolean, id: string) => ({
    id,
    current,
    authMethods: ['pwd'],
    ip: current ? null : '10.0.0.2',
    userAgent: null,
    createdAt: '2026-09-01T10:00:00.000Z',
    lastSeenAt: '2026-09-02T10:00:00.000Z',
    device: current
      ? { id: ID, name: 'Chrome · Linux', platform: 'web', clientVersion: null }
      : null,
  });

  it('kończy sesje i zarządza urządzeniami', async () => {
    let devices = [
      {
        id: ID,
        name: 'Laptop',
        platform: 'linux',
        clientVersion: '154.0',
        lastSeenAt: '2026-09-02T10:00:00.000Z',
        createdAt: '2026-09-01T10:00:00.000Z',
      },
    ];
    const { api, requests } = signedInRoutes({
      'GET /v1/me/sessions': {
        body: {
          items: [
            SESSION(true, TOKENS.sessionId),
            SESSION(false, '00000000-0000-4000-8000-0000000000bb'),
          ],
        },
      },
      'DELETE /v1/me/sessions/00000000-0000-4000-8000-0000000000bb': { status: 204 },
      'POST /v1/me/sessions/revoke-others': { body: { revoked: 1 } },
      'GET /v1/me/devices': () => ({ body: { items: devices } }),
      [`PATCH /v1/me/devices/${ID}`]: { status: 204 },
      [`DELETE /v1/me/devices/${ID}`]: () => {
        devices = [];
        return { status: 204 };
      },
    });
    renderPortal(api, '/sessions');
    expect(await screen.findByText('Ta sesja')).toBeInTheDocument();
    expect(screen.getByText('Nieznane urządzenie')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Zakończ' }));
    await userEvent.click(screen.getByRole('button', { name: 'Wyloguj pozostałe sesje' }));
    expect(await screen.findByText('Zakończono sesje: 1')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Zmień nazwę' }));
    const dialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.click(within(dialog as HTMLElement).getByRole('button', { name: 'Zapisz' }));
    await waitFor(() => expect(requests.some((request) => request.method === 'PATCH')).toBe(true));
    await userEvent.click(screen.getByRole('button', { name: 'Usuń' }));
    expect(await screen.findByText('Brak innych urządzeń')).toBeInTheDocument();
  });

  it('subskrypcja: zakup planu, portal płatności i płatności wyłączone', async () => {
    const assign = vi.fn();
    vi.stubGlobal('location', { ...window.location, assign });
    const limits = {
      cloudStorageBytes: 5 * 1024 ** 3,
      cloudMaxFileBytes: 1,
      assistantMonthlyTokens: 200000,
      devices: 5,
      fileVersionsRetentionDays: 30,
    };
    const enabled = signedInRoutes({
      'GET /v1/me/subscription': {
        body: {
          plan: 'free',
          status: 'active',
          currentPeriodEnd: '2026-10-01T00:00:00.000Z',
          limits,
          billingEnabled: true,
          manageable: true,
        },
      },
      'POST /v1/me/subscription/checkout': { body: { url: 'https://checkout.stripe.test/plus' } },
      'POST /v1/me/subscription/portal': { body: { url: 'https://billing.stripe.test/portal' } },
    });
    const first = renderPortal(enabled.api, '/subscription');
    expect(await screen.findByText('5 GB')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Przejdź na Plus' }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith('https://checkout.stripe.test/plus'));
    await userEvent.click(screen.getByRole('button', { name: 'Zarządzaj płatnościami' }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith('https://billing.stripe.test/portal'));
    first.unmount();
    const disabled = signedInRoutes({
      'GET /v1/me/subscription': {
        body: {
          plan: 'business',
          status: 'past_due',
          currentPeriodEnd: null,
          limits,
          billingEnabled: false,
          manageable: false,
        },
      },
    });
    renderPortal(disabled.api, '/subscription');
    expect(await screen.findByText(/Płatności online są niedostępne/)).toBeInTheDocument();
    expect(screen.getByText('zaległa płatność')).toBeInTheDocument();
    vi.unstubAllGlobals();
  });

  it('prywatność: eksport, pobranie, usunięcie konta i anulowanie', async () => {
    vi.stubGlobal(
      'URL',
      Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:x'), revokeObjectURL: vi.fn() }),
    );
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => undefined);
    let exports: unknown[] = [];
    let scheduled: string | null = null;
    const { api, requests } = signedInRoutes({
      'GET /v1/me': () => ({ body: { ...PROFILE, deletionScheduledAt: scheduled } }),
      'GET /v1/me/exports': () => ({ body: { items: exports } }),
      'POST /v1/me/exports': () => {
        exports = [
          {
            id: ID,
            status: 'ready',
            expiresAt: '2026-09-08T10:00:00.000Z',
            createdAt: '2026-09-01T10:00:00.000Z',
          },
        ];
        return { status: 202, body: exports[0] };
      },
      [`GET /v1/me/exports/${ID}`]: { raw: new Blob(['gz']) },
      'DELETE /v1/me': { status: 202, body: { deletionScheduledAt: '2026-10-01T10:00:00.000Z' } },
      'POST /v1/me/deletion/cancel': () => {
        scheduled = null;
        return { status: 204 };
      },
      'GET /v1/auth/oauth/providers': { body: { providers: [] } },
    });
    const first = renderPortal(api, '/privacy');
    expect(await screen.findByText('Brak przygotowanych kopii')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Przygotuj kopię' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Pobierz' }));
    await waitFor(() => expect(click).toHaveBeenCalled());

    await userEvent.click(screen.getByRole('button', { name: 'Usuń konto' }));
    const dialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open'));
    await userEvent.type(within(dialog as HTMLElement).getByLabelText('Potwierdź hasłem'), 'haslo');
    await userEvent.click(
      within(dialog as HTMLElement).getByRole('button', { name: 'Usuń konto' }),
    );
    expect(await screen.findByRole('heading', { name: 'Zaloguj się' })).toBeInTheDocument();
    expect(requests.find((request) => request.method === 'DELETE')?.body).toEqual({
      password: 'haslo',
    });
    first.unmount();

    scheduled = '2026-10-01T10:00:00.000Z';
    renderPortal(
      signedInRoutes({
        'GET /v1/me': () => ({
          body: { ...PROFILE, hasPassword: false, deletionScheduledAt: scheduled },
        }),
        'GET /v1/me/exports': { body: { items: [] } },
        'POST /v1/me/deletion/cancel': () => {
          scheduled = null;
          return { status: 204 };
        },
      }).api,
      '/privacy',
    );
    expect(await screen.findByText(/Usunięcie konta zaplanowano/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Anuluj usunięcie' }));
    expect(await screen.findByRole('button', { name: 'Usuń konto' })).toBeInTheDocument();
    click.mockRestore();
    vi.unstubAllGlobals();
  });

  it('organizacje: lista, utworzenie, domena, członkowie i połączenia SSO', async () => {
    let organizations: unknown[] = [];
    let org = {
      id: ID,
      slug: 'firma',
      name: 'Firma',
      role: 'owner',
      domain: null as string | null,
      domainVerified: false,
      domainVerificationRecord: null as unknown,
    };
    let connections = [
      { id: '00000000-0000-4000-8000-0000000000cc', protocol: 'saml', enabled: true },
    ];
    const { api, requests } = signedInRoutes({
      'GET /v1/organizations': () => ({ body: { items: organizations } }),
      'POST /v1/organizations': () => {
        organizations = [{ id: ID, slug: 'firma', name: 'Firma', role: 'owner' }];
        return { status: 201, body: org };
      },
      [`GET /v1/organizations/${ID}`]: () => ({ body: org }),
      [`GET /v1/organizations/${ID}/members`]: {
        body: {
          items: [{ userId: PROFILE.id, email: PROFILE.email, displayName: 'Anna', role: 'owner' }],
        },
      },
      [`GET /v1/organizations/${ID}/sso`]: () => ({ body: { items: connections } }),
      [`PUT /v1/organizations/${ID}/domain`]: () => {
        org = {
          ...org,
          domain: 'firma.test',
          domainVerificationRecord: {
            name: '_nexus-verification.firma.test',
            value: 'nexus-verification=abc',
          },
        };
        return { body: org };
      },
      [`POST /v1/organizations/${ID}/domain/verify`]: () => {
        org = { ...org, domainVerified: true, domainVerificationRecord: null };
        return { body: org };
      },
      [`POST /v1/organizations/${ID}/sso`]: {
        status: 201,
        body: { id: 'x', protocol: 'oidc', enabled: true },
      },
      [`PATCH /v1/organizations/${ID}/sso/00000000-0000-4000-8000-0000000000cc`]: () => {
        connections = connections.map((connection) => ({ ...connection, enabled: false }));
        return { status: 204 };
      },
    });
    const first = renderPortal(api, '/organizations');
    expect(await screen.findByText('Nie należysz do żadnej organizacji')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Nazwa'), 'Firma');
    await userEvent.type(screen.getByLabelText('Identyfikator (w adresach)'), 'FIRMA');
    await userEvent.click(screen.getByRole('button', { name: 'Utwórz organizację' }));
    expect(await screen.findByRole('link', { name: 'Firma' })).toBeInTheDocument();
    first.unmount();

    renderPortal(api, `/organizations/${ID}`);
    await userEvent.type(await screen.findByLabelText('Domena'), 'firma.test');
    await userEvent.click(screen.getByRole('button', { name: 'Ustaw domenę' }));
    expect(await screen.findByText('nexus-verification=abc')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Sprawdź rekord DNS' }));
    expect(await screen.findByText('Domena potwierdzona')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Metadane SP' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('switch'));
    await waitFor(() =>
      expect(screen.getByRole('switch')).toHaveAttribute('aria-checked', 'false'),
    );

    await userEvent.type(screen.getByLabelText('Adres wydawcy (issuer)'), 'https://idp.firma.test');
    await userEvent.type(screen.getByLabelText('Identyfikator klienta'), 'client');
    await userEvent.type(screen.getByLabelText('Sekret klienta'), 'secret');
    await userEvent.click(screen.getByRole('button', { name: 'Dodaj OIDC' }));
    await waitFor(() =>
      expect(
        requests.find((request) => request.method === 'POST' && request.path.endsWith('/sso'))
          ?.body,
      ).toEqual({
        protocol: 'oidc',
        issuer: 'https://idp.firma.test',
        clientId: 'client',
        clientSecret: 'secret',
      }),
    );
    await userEvent.click(screen.getByRole('button', { name: 'SAML 2.0' }));
    expect(screen.getByLabelText('Certyfikat podpisu IdP (PEM)')).toBeInTheDocument();
  });

  it('członek organizacji nie widzi ustawień domeny ani SSO', async () => {
    const { api } = signedInRoutes({
      [`GET /v1/organizations/${ID}`]: {
        body: {
          id: ID,
          slug: 'f',
          name: 'Firma',
          role: 'member',
          domain: 'f.test',
          domainVerified: true,
          domainVerificationRecord: null,
        },
      },
      [`GET /v1/organizations/${ID}/members`]: { body: { items: [] } },
    });
    renderPortal(api, `/organizations/${ID}`);
    expect(await screen.findByText('Domena potwierdzona')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ustaw domenę' })).not.toBeInTheDocument();
    expect(screen.queryByText('Logowanie firmowe (SSO)')).not.toBeInTheDocument();
  });
});
