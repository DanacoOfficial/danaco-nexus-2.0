import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const THEMES = ['light', 'dark', 'amoled', 'midnight'] as const;
const LIBRARIES = ['lit', 'react'] as const;
const SPECIMENS = [
  'buttons',
  'fields',
  'toggles',
  'cards',
  'tabs',
  'feedback',
  'side-panel',
  'toasts',
] as const;

async function open(page: Page, library: string, theme: string): Promise<void> {
  await page.goto(`/${library}.html?theme=${theme}`);
  await page.waitForSelector('body[data-ready="true"]');
  await page.evaluate(() => document.fonts.ready);
}

function differentPixels(a: Buffer, b: Buffer): number {
  const first = PNG.sync.read(a);
  const second = PNG.sync.read(b);
  if (first.width !== second.width || first.height !== second.height) {
    return Number.POSITIVE_INFINITY;
  }
  return pixelmatch(first.data, second.data, undefined, first.width, first.height, {
    threshold: 0,
  });
}

for (const theme of THEMES) {
  test.describe(`motyw ${theme}`, () => {
    test('zrzuty referencyjne komponentów (Lit)', async ({ page }) => {
      await open(page, 'lit', theme);
      for (const specimen of SPECIMENS) {
        await expect(page.locator(`[data-specimen="${specimen}"]`)).toHaveScreenshot(
          `${theme}-${specimen}.png`,
        );
      }
    });

    test('React renderuje się piksel w piksel jak Lit', async ({ browser }) => {
      const pages = await Promise.all(
        LIBRARIES.map(() => browser.newPage({ reducedMotion: 'reduce' })),
      );
      await Promise.all(
        LIBRARIES.map((library, index) => open(pages[index] as Page, library, theme)),
      );
      for (const specimen of SPECIMENS) {
        const [lit, react] = await Promise.all(
          pages.map((page) => page.locator(`[data-specimen="${specimen}"]`).screenshot()),
        );
        expect(differentPixels(lit as Buffer, react as Buffer), `${specimen}`).toBe(0);
      }
      for (const overlay of ['dialog', 'menu'] as const) {
        const shots = await Promise.all(
          pages.map(async (page) => {
            await page.evaluate(
              (name) => (window as unknown as Record<string, () => void>)[`open${name}`]?.(),
              overlay === 'dialog' ? 'Dialog' : 'Menu',
            );
            const locator = page.locator(overlay === 'dialog' ? '.nx-dialog' : '.nx-menu');
            await expect(locator).toBeVisible();
            return locator.screenshot();
          }),
        );
        expect(differentPixels(shots[0] as Buffer, shots[1] as Buffer), overlay).toBe(0);
        const litPage = pages[0] as Page;
        await expect(
          litPage.locator(overlay === 'dialog' ? '.nx-dialog' : '.nx-menu'),
        ).toHaveScreenshot(`${theme}-${overlay}.png`);
        await Promise.all(pages.map((page) => page.keyboard.press('Escape')));
      }
      await Promise.all(pages.map((page) => page.close()));
    });

    for (const library of LIBRARIES) {
      test(`axe: brak naruszeń serious i critical (${library})`, async ({ page }) => {
        await open(page, library, theme);
        const results = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
          .analyze();
        const blocking = results.violations.filter((violation) =>
          ['serious', 'critical'].includes(violation.impact ?? ''),
        );
        expect(
          blocking.map(
            (violation) =>
              `${violation.id}: ${violation.nodes.map((node) => node.target.join(' ')).join(', ')}`,
          ),
        ).toEqual([]);
      });
    }
  });
}
