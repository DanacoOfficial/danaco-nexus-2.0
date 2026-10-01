import { describe, expect, it } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PROFILE, renderPortal, signedInRoutes } from './fake-api.tsx';
import { INVITATION_KEY } from '../../src/pages/account/family.tsx';
import { toPolicies } from '../../src/pages/account/browser-policies.tsx';

const CHILD = '00000000-0000-4000-8000-0000000000c1';
const ORG = '00000000-0000-4000-8000-0000000000e1';
const FAMILY = {
  id: '00000000-0000-4000-8000-0000000000f1',
  role: 'parent',
  members: [
    { userId: PROFILE.id, email: PROFILE.email, displayName: 'Anna Test', role: 'parent' },
    { userId: CHILD, email: 'jas@nexus.test', displayName: 'Jaś', role: 'child' },
  ],
};
const SETTINGS = {
  mode: 'blocklist',
  allowedSites: [],
  blockedSites: ['gry.example'],
  safeSearch: true,
  updatedAt: null,
};

describe('rodzina', () => {
  it('bez rodziny pozwala ją utworzyć', async () => {
    let created = false;
    const { api, requests } = signedInRoutes({
      'GET /v1/families/me': () =>
        created
          ? { body: { ...FAMILY, members: [FAMILY.members[0]] } }
          : { status: 404, body: { code: 'family_not_found' } },
      'POST /v1/families': () => {
        created = true;
        return { status: 201, body: FAMILY };
      },
    });
    renderPortal(api, '/family');
    await userEvent.click(await screen.findByRole('button', { name: 'Utwórz rodzinę' }));
    expect(await screen.findByRole('button', { name: 'Zaproś do rodziny' })).toBeInTheDocument();
    expect(
      requests.some((request) => request.method === 'POST' && request.path === '/v1/families'),
    ).toBe(true);
  });

  it('rodzic zaprasza, zmienia ustawienia dziecka i usuwa członka', async () => {
    const { api, requests } = signedInRoutes({
      'GET /v1/families/me': { body: FAMILY },
      [`GET /v1/families/members/${CHILD}/settings`]: { body: SETTINGS },
      [`PUT /v1/families/members/${CHILD}/settings`]: (request) => ({
        body: { ...(request.body as object), updatedAt: '2026-09-30T10:00:00.000Z' },
      }),
      'POST /v1/families/invitations': { status: 204 },
      [`DELETE /v1/families/members/${CHILD}`]: { status: 409, body: { code: 'last_parent' } },
    });
    renderPortal(api, '/family');
    const blocked = await screen.findByLabelText('Zablokowane strony (jedna w wierszu)');
    // Wartość pola ustawia efekt po wczytaniu ustawień — asercja czeka na nią.
    await waitFor(() => expect(blocked).toHaveValue('gry.example'));

    await userEvent.click(screen.getByLabelText('Tylko dozwolone strony'));
    const allowed = screen.getByLabelText('Dozwolone strony (jedna w wierszu)');
    await userEvent.type(allowed, 'szkola.edu.pl{enter}  {enter}wiki.example');
    await userEvent.click(screen.getByRole('switch', { name: 'Bezpieczne wyszukiwanie' }));
    await userEvent.click(screen.getByRole('button', { name: 'Zapisz' }));
    await waitFor(() =>
      expect(requests.find((request) => request.method === 'PUT')?.body).toEqual({
        mode: 'allowlist',
        allowedSites: ['szkola.edu.pl', 'wiki.example'],
        blockedSites: ['gry.example'],
        safeSearch: false,
      }),
    );

    await userEvent.click(screen.getByLabelText('Tylko dozwolone strony'));
    await userEvent.click(screen.getByLabelText('Wszystkie strony poza zablokowanymi'));
    await userEvent.type(
      screen.getByLabelText('Zablokowane strony (jedna w wierszu)'),
      '{enter}kasyno.example',
    );

    await userEvent.type(screen.getByLabelText('Adres e-mail konta Nexus'), 'tata@nexus.test');
    await userEvent.selectOptions(screen.getByLabelText('Rola'), 'parent');
    await userEvent.click(screen.getByRole('button', { name: 'Zaproś do rodziny' }));
    await waitFor(() =>
      expect(requests.find((request) => request.path === '/v1/families/invitations')?.body).toEqual(
        {
          email: 'tata@nexus.test',
          role: 'parent',
          locale: 'pl',
        },
      ),
    );

    await userEvent.click(screen.getByRole('button', { name: 'Usuń z rodziny' }));
    expect(
      await screen.findByText('Rodzina musi mieć co najmniej jednego rodzica.'),
    ).toBeInTheDocument();
  });

  it('dziecko widzi swoje ustawienia tylko do odczytu', async () => {
    const { api } = signedInRoutes({
      'GET /v1/me': { body: { ...PROFILE, id: CHILD } },
      'GET /v1/families/me': { body: { ...FAMILY, role: 'child' } },
      [`GET /v1/families/members/${CHILD}/settings`]: { body: SETTINGS },
    });
    renderPortal(api, '/family');
    expect(await screen.findByText('Ustawienia przeglądania ustala rodzic.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Zaproś do rodziny' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Usuń z rodziny' })).not.toBeInTheDocument();
  });

  it('link z zaproszenia zapamiętuje token, a strona Rodzina pozwala je przyjąć', async () => {
    sessionStorage.clear();
    let joined = false;
    const { api, requests } = signedInRoutes({
      'GET /v1/families/me': () =>
        joined
          ? { body: { ...FAMILY, role: 'child' } }
          : { status: 404, body: { code: 'family_not_found' } },
      'POST /v1/families/invitations/accept': (request) => {
        if ((request.body as { token: string }).token !== 'zaproszenie-123') {
          return { status: 400, body: { code: 'invitation_invalid' } };
        }
        joined = true;
        return { body: FAMILY };
      },
      [`GET /v1/families/members/${CHILD}/settings`]: { body: SETTINGS },
    });
    renderPortal(api, '/family/accept#token=zaproszenie-123');
    await userEvent.click(await screen.findByRole('button', { name: 'Przyjmij zaproszenie' }));
    await waitFor(() => expect(sessionStorage.getItem(INVITATION_KEY)).toBeNull());
    expect(requests.some((request) => request.path === '/v1/families/invitations/accept')).toBe(
      true,
    );
  });

  it('błąd wczytywania rodziny inny niż brak rodziny jest pokazywany', async () => {
    const { api } = signedInRoutes({
      'GET /v1/families/me': { status: 500, body: { code: 'unexpected_error' } },
    });
    renderPortal(api, '/family/accept');
    expect(await screen.findByRole('button', { name: 'Spróbuj ponownie' })).toBeInTheDocument();
  });
});

describe('zasady przeglądarki organizacji', () => {
  it('administrator ustawia zasady; puste pola są pomijane', async () => {
    const { api, requests } = signedInRoutes({
      [`GET /v1/organizations/${ORG}`]: {
        body: {
          id: ORG,
          slug: 'szkola',
          name: 'Szkoła',
          role: 'owner',
          domain: null,
          domainVerified: false,
          domainVerificationRecord: null,
        },
      },
      [`GET /v1/organizations/${ORG}/members`]: { body: { items: [] } },
      [`GET /v1/organizations/${ORG}/sso`]: { body: { items: [] } },
      [`GET /v1/organizations/${ORG}/browser-policies`]: {
        body: {
          URLBlocklist: ['gry.example'],
          IncognitoModeAvailability: 1,
          PasswordManagerEnabled: false,
          ExtensionInstallForcelist: [
            'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;https://clients2.google.com/service/update2/crx',
            'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb;https://updates.example/crx',
          ],
        },
      },
      [`PUT /v1/organizations/${ORG}/browser-policies`]: (request) => ({ body: request.body }),
    });
    renderPortal(api, `/organizations/${ORG}`);
    const blocklist = await screen.findByLabelText('Blokowane adresy (jeden w wierszu)');
    await waitFor(() => expect(blocklist).toHaveValue('gry.example'));
    await userEvent.type(
      screen.getByLabelText('Wyjątki od blokady (jeden w wierszu)'),
      'docs.example',
    );
    await userEvent.type(
      screen.getByLabelText('Blokowane rozszerzenia (identyfikator albo *, jeden w wierszu)'),
      '*',
    );
    const forcelist = screen.getByLabelText(
      'Rozszerzenia instalowane obowiązkowo z Chrome Web Store (identyfikator, jeden w wierszu; albo identyfikator;adres aktualizacji)',
    );
    // Wpis z adresem CWS jest pokazany samym identyfikatorem, własny adres aktualizacji — w całości.
    expect(forcelist).toHaveValue(
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\nbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb;https://updates.example/crx',
    );
    await userEvent.type(forcelist, '{enter}cccccccccccccccccccccccccccccccc');
    await userEvent.selectOptions(screen.getByLabelText('Logowanie w przeglądarce'), '2');
    await userEvent.selectOptions(screen.getByLabelText('Bezpieczne wyszukiwanie'), 'true');
    await userEvent.selectOptions(screen.getByLabelText('Tryb incognito'), '');
    const saveButtons = screen.getAllByRole('button', { name: 'Zapisz' });
    await userEvent.click(saveButtons[saveButtons.length - 1] as HTMLElement);
    await waitFor(() =>
      expect(requests.find((request) => request.method === 'PUT')?.body).toEqual({
        URLBlocklist: ['gry.example'],
        URLAllowlist: ['docs.example'],
        ExtensionInstallBlocklist: ['*'],
        ExtensionInstallForcelist: [
          'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;https://clients2.google.com/service/update2/crx',
          'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb;https://updates.example/crx',
          'cccccccccccccccccccccccccccccccc;https://clients2.google.com/service/update2/crx',
        ],
        PasswordManagerEnabled: false,
        ForceGoogleSafeSearch: true,
        BrowserSignin: 2,
      }),
    );
  });

  it('pusty formularz daje puste zasady', () => {
    expect(
      toPolicies({
        blocklist: ' \n',
        allowlist: '',
        extensionBlocklist: '',
        extensionForcelist: '',
        incognito: '',
        passwordManager: 'true',
        safeSearch: '',
        signin: '',
      }),
    ).toEqual({ PasswordManagerEnabled: true });
  });
});
