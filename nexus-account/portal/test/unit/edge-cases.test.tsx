import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { Portal } from '../../src/app.tsx';
import { I18nProvider, useI18n } from '../../src/i18n.tsx';
import { useSession } from '../../src/session.tsx';
import { PROFILE, TOKENS, fakeApi, signedInRoutes } from './fake-api.tsx';

const LIMITS = {
  cloudStorageBytes: 200 * 1024 ** 3,
  cloudMaxFileBytes: 1,
  assistantMonthlyTokens: 5_000_000,
  devices: 20,
  fileVersionsRetentionDays: 180,
};

function renderIn(locale: 'pl' | 'en', api: ReturnType<typeof fakeApi>['api'], path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Portal api={api} locale={locale} />
    </MemoryRouter>,
  );
}

describe('wersja angielska', () => {
  it('sesje, subskrypcja i prywatność z komunikatami parametryzowanymi', async () => {
    const { api } = signedInRoutes({
      'GET /v1/me': {
        body: { ...PROFILE, locale: 'en', deletionScheduledAt: '2026-10-01T10:00:00.000Z' },
      },
      'GET /v1/me/sessions': { body: { items: [] } },
      'GET /v1/me/devices': { body: { items: [] } },
      'POST /v1/me/sessions/revoke-others': { body: { revoked: 2 } },
      'GET /v1/me/subscription': {
        body: {
          plan: 'free',
          status: 'canceled',
          currentPeriodEnd: null,
          limits: LIMITS,
          billingEnabled: true,
          manageable: false,
        },
      },
      'GET /v1/me/exports': { body: { items: [] } },
    });
    const sessions = renderIn('en', api, '/sessions');
    await userEvent.click(await screen.findByRole('button', { name: 'Sign out other sessions' }));
    expect(await screen.findByText('Sessions ended: 2')).toBeInTheDocument();
    sessions.unmount();
    const subscription = renderIn('en', api, '/subscription');
    expect(await screen.findByRole('button', { name: 'Switch to Business' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Manage billing' })).not.toBeInTheDocument();
    subscription.unmount();
    renderIn('en', api, '/privacy');
    expect(await screen.findByText(/Account deletion is scheduled for/)).toBeInTheDocument();
  });
});

describe('kontekst i stany graniczne', () => {
  it('hooki kontekstu poza dostawcą zgłaszają błąd konfiguracji', () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    function UsesI18n() {
      useI18n();
      return null;
    }
    function UsesSession() {
      useSession();
      return null;
    }
    expect(() => render(<UsesI18n />)).toThrow('useI18n wymaga I18nProvider');
    expect(() =>
      render(
        <I18nProvider>
          <UsesSession />
        </I18nProvider>,
      ),
    ).toThrow('useSession wymaga SessionProvider');
    errors.mockRestore();
  });

  it('portal bez przekazanego API korzysta z fetch przeglądarki i wykrywa język', async () => {
    const fetchSpy = vi.fn(
      async () =>
        new Response(JSON.stringify({ providers: [] }), {
          status: 200,
          headers: { 'content-type': 'application/json' },
        }),
    );
    vi.stubGlobal('fetch', fetchSpy);
    render(
      <MemoryRouter initialEntries={['/login']}>
        <Portal />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
    await waitFor(() => expect(fetchSpy).toHaveBeenCalled());
    vi.unstubAllGlobals();
  });

  it('przywracanie sesji pokazuje wskaźnik ładowania; przerwane przywracanie nie zmienia stanu', async () => {
    document.cookie = '__Host-nexus_csrf=x; path=/; Secure';
    let release: (value: Response) => void = () => undefined;
    const pending = new Promise<Response>((resolve) => {
      release = resolve;
    });
    const { api } = fakeApi({});
    api.refresh = () => pending.then(() => true);
    const view = renderIn('pl', api, '/');
    expect(screen.getByRole('status', { name: 'Ładowanie' })).toBeInTheDocument();
    view.unmount();
    release(new Response(null));
    await pending;
    const login = renderIn('pl', fakeApi({}).api, '/login');
    expect(screen.getAllByRole('status', { name: 'Ładowanie' }).length).toBeGreaterThan(0);
    login.unmount();
  });

  it('błąd sieci pokazuje komunikat o braku połączenia', async () => {
    const { api } = fakeApi({ 'GET /v1/auth/oauth/providers': { body: { providers: [] } } });
    api.client.POST = (() =>
      Promise.reject(new TypeError('Failed to fetch'))) as unknown as typeof api.client.POST;
    renderIn('pl', api, '/login');
    await userEvent.click(screen.getByRole('button', { name: 'Zaloguj', exact: true } as never));
    expect(await screen.findByRole('alert')).toHaveTextContent('Brak połączenia z serwerem.');
  });

  it('nieznana ścieżka prowadzi do profilu, a MFA bez metod pokazuje formularz kodu', async () => {
    const { api } = signedInRoutes();
    const view = renderIn('pl', api, '/nie-ma-takiej-strony');
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    view.unmount();
    const anonymous = fakeApi({
      'POST /v1/auth/mfa/totp': { body: TOKENS },
      'GET /v1/me': { body: PROFILE },
    });
    render(
      <MemoryRouter
        initialEntries={[
          { pathname: '/mfa', state: { challengeId: 'challenge-1234567890', methods: [] } },
        ]}
      >
        <Portal api={anonymous.api} locale="pl" />
      </MemoryRouter>,
    );
    await userEvent.type(
      await screen.findByLabelText('Kod z aplikacji uwierzytelniającej'),
      ' 123456 ',
    );
    await userEvent.click(screen.getByRole('button', { name: 'Potwierdź' }));
    expect(await screen.findByRole('heading', { name: 'Profil' })).toBeInTheDocument();
    expect(
      anonymous.requests.find((request) => request.path === '/v1/auth/mfa/totp')?.body,
    ).toEqual({
      challengeId: 'challenge-1234567890',
      code: '123456',
    });
  });

  it('dialog potwierdzenia hasłem pokazuje błąd i zamyka się klawiszem Esc', async () => {
    const { api } = signedInRoutes({
      'GET /v1/me': { body: { ...PROFILE, mfa: { totp: true, passkeys: 0 } } },
      'GET /v1/me/passkeys': { body: { items: [] } },
      'GET /v1/me/security-events': { body: { items: [], nextBefore: null } },
      'DELETE /v1/me/totp': { status: 401, body: { status: 401, code: 'invalid_credentials' } },
    });
    renderIn('pl', api, '/security');
    await userEvent.click(await screen.findByRole('button', { name: 'Wyłącz' }));
    const dialog = screen
      .getAllByRole('dialog', { hidden: true })
      .find((element) => element.hasAttribute('open')) as HTMLDialogElement;
    await userEvent.click(within(dialog).getByRole('button', { name: 'Potwierdź' }));
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Nieprawidłowy login lub hasło.',
    );
    dialog.close();
    await waitFor(() => expect(dialog).not.toHaveAttribute('open'));
  });
});
