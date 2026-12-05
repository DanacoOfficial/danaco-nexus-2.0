// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/auth.spec.ts
// Responsibility:   Implements auth.spec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { AxeBuilder } from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const OUTPUT_DIR = process.env["SCREENSHOT_DIR"];
const WIDTHS = [360, 1280] as const;
const THEMES = ["light", "dark"] as const;
const BLOCKING_IMPACTS = new Set(["serious", "critical", "moderate"]);

const STATES = [
  "sign-in-empty",
  "sign-in-error",
  "sign-in-submitting",
  "sign-in-passkey",
  "sign-in-no-webauthn",
  "mfa-totp",
  "mfa-error",
  "mfa-submitting",
  "mfa-passkey",
  "totp-enrollment",
  "recovery-codes",
  "registration-empty",
  "registration-error",
  "password-reset-empty",
  "password-reset-sent",
  "new-password-empty",
  "new-password-error",
] as const;

// WebAuthn wymaga domeny zgodnej z rpId; adres IP nie jest dozwolony, a `localhost` jest.
test.use({ baseURL: "http://localhost:4173" });

function collectConsoleErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => {
    errors.push(error.message);
  });
  return errors;
}

async function capture(page: Page, state: string, width: number, theme: string): Promise<void> {
  if (OUTPUT_DIR === undefined) return;
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: `${OUTPUT_DIR}/${theme}-${String(width)}-auth-${state}.png`,
    fullPage: true,
  });
}

for (const theme of THEMES) {
  for (const state of STATES) {
    test(`axe: ${state}, motyw ${theme}`, async ({ page }) => {
      const errors = collectConsoleErrors(page);
      await page.emulateMedia({ colorScheme: theme });
      await page.goto(`/auth.html?stan=${state}`);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      const result = await new AxeBuilder({ page }).analyze();
      const blocking = result.violations.filter(
        (violation) => violation.impact && BLOCKING_IMPACTS.has(violation.impact),
      );
      expect(blocking.map((violation) => `${violation.id}: ${violation.help}`)).toEqual([]);
      expect(errors).toEqual([]);
    });
  }
}

test("przeglądarka bez WebAuthn nie pokazuje przycisku klucza dostępu", async ({ page }) => {
  await page.goto("/auth.html?stan=sign-in-no-webauthn");
  await expect(page.getByRole("button", { name: "Zaloguj się", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /kluczem dostępu/ })).toHaveCount(0);
});

test("logowanie kluczem dostępu z wirtualnym uwierzytelniaczem kończy się zdarzeniem sukcesu", async ({
  page,
  context,
}) => {
  const errors = collectConsoleErrors(page);
  await page.goto("/auth.html?stan=sign-in-passkey");
  const cdp = await context.newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  await cdp.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
      automaticPresenceSimulation: true,
    },
  });

  await page.evaluate(async () => {
    await navigator.credentials.create({
      publicKey: {
        challenge: crypto.getRandomValues(new Uint8Array(32)),
        rp: { id: location.hostname, name: "Nexus" },
        user: {
          id: crypto.getRandomValues(new Uint8Array(16)),
          name: "anna.kowalska@example.pl",
          displayName: "Anna Kowalska",
        },
        pubKeyCredParams: [{ type: "public-key", alg: -7 }],
        authenticatorSelection: { residentKey: "required", userVerification: "required" },
      },
    });
  });

  await page.getByRole("button", { name: "Zaloguj się kluczem dostępu" }).click();
  const event = page.getByRole("status").filter({ hasText: "Zdarzenie:" });
  await expect(event).toHaveAttribute("data-event", "passkey-success");
  await expect(event).toHaveText("Zdarzenie: logowanie kluczem dostępu zakończone");
  expect(errors).toEqual([]);
});

test("formularz logowania: walidacja po stronie przeglądarki i fokus na błędnym polu", async ({
  page,
}) => {
  await page.goto("/auth.html?stan=sign-in-empty");
  await page.getByRole("button", { name: "Zaloguj się", exact: true }).click();
  await expect(page.getByText("Podaj adres e-mail.")).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Adres e-mail" })).toBeFocused();
  await page.getByRole("textbox", { name: "Adres e-mail" }).fill("anna.kowalska@example.pl");
  await page.locator('input[name="password"]').fill("tajne-haslo");
  await page.getByRole("button", { name: "Pokaż hasło" }).click();
  await expect(page.locator('input[name="password"]')).toHaveAttribute("type", "text");
});

test("drugi składnik: przełączenie na kod zapasowy przenosi fokus", async ({ page }) => {
  await page.goto("/auth.html?stan=mfa-totp");
  await expect(page.getByRole("textbox", { name: "Kod z aplikacji" })).toBeFocused();
  await page.getByRole("button", { name: "Użyj kodu zapasowego" }).click();
  await expect(page.getByRole("textbox", { name: "Kod zapasowy" })).toBeFocused();
});

for (const width of WIDTHS) {
  for (const theme of THEMES) {
    test(`zrzuty ekranów logowania ${String(width)} px, motyw ${theme}`, async ({ page }) => {
      test.skip(OUTPUT_DIR === undefined, "Zrzuty powstają tylko po ustawieniu SCREENSHOT_DIR");
      const errors = collectConsoleErrors(page);
      await page.setViewportSize({ width, height: 900 });
      await page.emulateMedia({ colorScheme: theme });
      for (const state of STATES) {
        await page.goto(`/auth.html?stan=${state}`);
        await capture(page, state, width, theme);
      }
      expect(errors).toEqual([]);
    });
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
