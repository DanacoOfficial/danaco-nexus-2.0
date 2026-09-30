import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { randomBytes } from 'node:crypto';
import { NobleCryptoPlugin, ScureBase32Plugin, TOTP } from 'otplib';

const PASSWORD = 'Dluga-fraza-hasla-2026';

async function lastMail(address: string): Promise<string> {
  const api = process.env.MAILPIT_API ?? '';
  for (let attempt = 0; attempt < 50; attempt += 1) {
    const search = await fetch(
      `${api}/search?query=${encodeURIComponent(`to:"${address}"`)}&limit=1`,
    );
    const { messages } = (await search.json()) as { messages: { ID: string }[] };
    const [latest] = messages;
    if (latest !== undefined) {
      return ((await (await fetch(`${api}/message/${latest.ID}`)).json()) as { Text: string }).Text;
    }
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`Brak wiadomości do ${address}`);
}

const linkFrom = (text: string) => {
  const match = /(https?:\/\/\S+#token=[\w-]+)/.exec(text);
  if (!match?.[1]) throw new Error('Brak linku w wiadomości');
  return new URL(match[1]);
};

/** Audyt dostępności: zero naruszeń poziomu serious i critical (bramka F4/F9). */
async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  const blocking = results.violations.filter((violation) =>
    ['serious', 'critical'].includes(violation.impact ?? ''),
  );
  expect(blocking, JSON.stringify(blocking.map((violation) => violation.id))).toEqual([]);
}

async function registerAndVerify(page: Page, email: string) {
  await page.goto('/register');
  await expectAccessible(page);
  await page.getByLabel('Adres e-mail').fill(email);
  await page.getByLabel('Imię lub pseudonim').fill('Anna E2E');
  await page.getByLabel('Hasło').fill(PASSWORD);
  await page.getByRole('button', { name: 'Załóż konto' }).click();
  await expect(page.getByText('Sprawdź skrzynkę')).toBeVisible();
  const link = linkFrom(await lastMail(email));
  await page.goto(`${link.pathname}${link.hash}`);
  await expect(page.getByText('Adres potwierdzony')).toBeVisible();
}

async function signIn(page: Page, email: string) {
  await page.goto('/login');
  await page.getByLabel('E-mail lub nazwa użytkownika').fill(email);
  await page.getByLabel('Hasło', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Zaloguj', exact: true }).click();
}

test('rejestracja, logowanie, TOTP z drugim składnikiem i wylogowanie pozostałych sesji', async ({
  page,
}) => {
  const email = `e2e-${randomBytes(4).toString('hex')}@nexus.test`;
  await registerAndVerify(page, email);

  await signIn(page, email);
  await expect(page.getByRole('heading', { name: 'Profil' })).toBeVisible();
  await expectAccessible(page);

  await page.getByRole('link', { name: 'Bezpieczeństwo' }).click();
  await page.getByRole('button', { name: 'Włącz' }).click();
  const secret = (await page.locator('.nx-code').nth(1).textContent()) ?? '';
  const totp = new TOTP({
    secret,
    crypto: new NobleCryptoPlugin(),
    base32: new ScureBase32Plugin(),
  });
  await page.getByLabel('Kod z aplikacji').fill(await totp.generate());
  await page.getByRole('button', { name: 'Potwierdź' }).click();
  await expect(page.getByRole('heading', { name: 'Kody zapasowe' })).toBeVisible();
  const recoveryCode = (await page.locator('li.nx-code').first().textContent()) ?? '';
  await expectAccessible(page);

  await page.getByRole('button', { name: 'Wyloguj' }).click();
  await expect(page.getByRole('heading', { name: 'Zaloguj się' })).toBeVisible();
  await signIn(page, email);
  await expect(page.getByRole('heading', { name: 'Potwierdź tożsamość' })).toBeVisible();
  await expectAccessible(page);
  await page.getByRole('button', { name: 'Użyj kodu zapasowego' }).click();
  await page.getByLabel('Kod zapasowy').fill(recoveryCode);
  await page.getByRole('button', { name: 'Potwierdź' }).click();
  await expect(page.getByRole('heading', { name: 'Profil' })).toBeVisible();

  // Po przeładowaniu strony sesję przywraca refresh token z ciasteczka HttpOnly.
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Profil' })).toBeVisible();

  await page.getByRole('link', { name: 'Urządzenia i sesje' }).click();
  await expect(page.getByText('Ta sesja')).toBeVisible();
  await expectAccessible(page);
  await page.getByRole('button', { name: 'Wyloguj pozostałe sesje' }).click();
  await expect(page.getByText(/Zakończono sesje: \d+/)).toBeVisible();
});

test('passkey: dodanie w ustawieniach i logowanie bez hasła', async ({ page, context }) => {
  const cdp = await context.newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  await cdp.send('WebAuthn.addVirtualAuthenticator', {
    options: {
      protocol: 'ctap2',
      transport: 'internal',
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
      automaticPresenceSimulation: true,
    },
  });
  const email = `passkey-${randomBytes(4).toString('hex')}@nexus.test`;
  await registerAndVerify(page, email);
  await signIn(page, email);
  await page.getByRole('link', { name: 'Bezpieczeństwo' }).click();
  await page.getByRole('button', { name: 'Dodaj klucz dostępu' }).click();
  await expect(page.getByText('Klucz dostępu', { exact: true })).toBeVisible();

  await page.getByRole('button', { name: 'Wyloguj' }).click();
  await page.getByRole('button', { name: 'Zaloguj kluczem dostępu' }).click();
  await expect(page.getByRole('heading', { name: 'Profil' })).toBeVisible();
  await expect(page.getByText(email)).toBeVisible();
});

test('prywatność: eksport danych i zaplanowanie usunięcia konta', async ({ page }) => {
  const email = `privacy-${randomBytes(4).toString('hex')}@nexus.test`;
  await registerAndVerify(page, email);
  await signIn(page, email);
  await page.getByRole('link', { name: 'Prywatność' }).click();
  await page.getByRole('button', { name: 'Przygotuj kopię' }).click();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Pobierz' }).click();
  expect((await download).suggestedFilename()).toMatch(/^nexus-account-.+\.json\.gz$/);
  await expectAccessible(page);

  await page.getByRole('button', { name: 'Usuń konto' }).first().click();
  await page.getByRole('dialog').getByLabel('Potwierdź hasłem').fill(PASSWORD);
  await page.getByRole('dialog').getByRole('button', { name: 'Usuń konto' }).click();
  await expect(page.getByRole('heading', { name: 'Zaloguj się' })).toBeVisible();

  await signIn(page, email);
  await page.getByRole('link', { name: 'Prywatność' }).click();
  await expect(page.getByText(/Usunięcie konta zaplanowano/)).toBeVisible();
  await page.getByRole('button', { name: 'Anuluj usunięcie' }).click();
  await expect(page.getByRole('button', { name: 'Usuń konto' })).toBeVisible();
});

test('błędne hasło i nieznane konto dają ten sam komunikat', async ({ page }) => {
  await page.goto('/login');
  await expectAccessible(page);
  await page
    .getByLabel('E-mail lub nazwa użytkownika')
    .fill(`brak-${randomBytes(4).toString('hex')}@nexus.test`);
  await page.getByLabel('Hasło', { exact: true }).fill('niepoprawne-haslo');
  await page.getByRole('button', { name: 'Zaloguj', exact: true }).click();
  await expect(page.getByRole('alert')).toHaveText('Nieprawidłowy login lub hasło.');
});
