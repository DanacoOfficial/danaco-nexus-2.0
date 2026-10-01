import { afterEach, describe, expect, it, vi } from 'vitest';
import { userEvent } from 'vitest/browser';
import { cleanup, mount, shadow } from './setup.ts';
import type {
  NxAvatar,
  NxEmptyState,
  NxProgress,
  NxSidePanel,
  NxSpinner,
  NxToastRegion,
  NxBadge,
} from '../src/index.ts';
import { initials, moveIndex } from '../src/shared.ts';

afterEach(cleanup);

describe('funkcje pomocnicze', () => {
  it('tworzy inicjały z imienia i nazwiska', () => {
    expect(initials('Anna Maria Kowalska')).toBe('AK');
    expect(initials('  anna ')).toBe('A');
    expect(initials('')).toBe('');
  });
  it('przesuwa indeks z zawijaniem', () => {
    expect(moveIndex(2, 'ArrowDown', 3)).toBe(0);
    expect(moveIndex(0, 'ArrowLeft', 3)).toBe(2);
    expect(moveIndex(1, 'Home', 3)).toBe(0);
    expect(moveIndex(1, 'End', 3)).toBe(2);
    expect(moveIndex(1, 'Enter', 3)).toBeUndefined();
  });
});

describe('nx-toast-region', () => {
  it('pokazuje komunikaty, zamyka je i usuwa automatycznie poza błędami', async () => {
    vi.useFakeTimers();
    const region = await mount<NxToastRegion>(
      '<nx-toast-region duration="1000"></nx-toast-region>',
    );
    region.show('Zapisano', 'success');
    const errorId = region.show('Błąd wysyłania', 'danger');
    region.show('Informacja');
    await region.updateComplete;
    expect(shadow(region, '[role="status"]').getAttribute('aria-live')).toBe('polite');
    expect(region.shadowRoot?.querySelectorAll('.nx-toast').length).toBe(3);
    vi.advanceTimersByTime(1000);
    await region.updateComplete;
    expect(region.messages.map((message) => message.id)).toEqual([errorId]);
    vi.useRealTimers();
    shadow<HTMLButtonElement>(region, '.nx-toast button').click();
    await region.updateComplete;
    expect(region.messages).toEqual([]);
  });
});

describe('elementy informacyjne', () => {
  it('spinner ma rolę status i etykietę', async () => {
    const spinner = await mount<NxSpinner>('<nx-spinner></nx-spinner>');
    expect(shadow(spinner, '[role="status"]').getAttribute('aria-label')).toBe('Ładowanie');
  });

  it('pasek postępu ogranicza wartość i obsługuje stan nieokreślony', async () => {
    const progress = await mount<NxProgress>(
      '<nx-progress label="Wysyłanie" value="150" max="100"></nx-progress>',
    );
    expect(shadow<HTMLElement>(progress, '.nx-progress__bar').style.transform).toBe('scaleX(1)');
    progress.value = 25;
    await progress.updateComplete;
    expect(shadow<HTMLElement>(progress, '.nx-progress__bar').style.transform).toBe('scaleX(0.25)');
    expect(shadow(progress, '[role="progressbar"]').getAttribute('aria-valuenow')).toBe('25');
    progress.value = -5;
    await progress.updateComplete;
    expect(shadow<HTMLElement>(progress, '.nx-progress__bar').style.transform).toBe('scaleX(0)');
    const indeterminate = await mount<NxProgress>('<nx-progress label="Czekaj"></nx-progress>');
    expect(shadow(indeterminate, '[role="progressbar"]').hasAttribute('aria-valuenow')).toBe(false);
  });

  it('pusty stan pokazuje opis tylko gdy podany', async () => {
    const empty = await mount<NxEmptyState>(
      '<nx-empty-state heading="Brak kolekcji" description="Utwórz pierwszą"></nx-empty-state>',
    );
    expect(shadow(empty, 'h2').textContent).toBe('Brak kolekcji');
    expect(shadow(empty, 'p').textContent).toBe('Utwórz pierwszą');
    const bare = await mount<NxEmptyState>('<nx-empty-state heading="Pusto"></nx-empty-state>');
    expect(bare.shadowRoot?.querySelector('p')).toBeNull();
  });

  it('awatar pokazuje zdjęcie albo inicjały, znacznik ma ton', async () => {
    const avatar = await mount<NxAvatar>('<nx-avatar name="Jan Nowak" size="large"></nx-avatar>');
    expect(shadow(avatar, '[role="img"]').textContent?.trim()).toBe('JN');
    expect(shadow(avatar, '[role="img"]').getAttribute('aria-label')).toBe('Jan Nowak');
    avatar.src = 'data:image/gif;base64,R0lGODlhAQABAAAAACw=';
    await avatar.updateComplete;
    expect(shadow(avatar, 'img').getAttribute('alt')).toBe('');
    const badge = await mount<NxBadge>('<nx-badge tone="danger">3</nx-badge>');
    expect(shadow(badge, '.nx-badge').getAttribute('data-tone')).toBe('danger');
  });
});

describe('nx-side-panel', () => {
  it('zmienia szerokość strzałkami w granicach i zgłasza resize', async () => {
    const panel = await mount<NxSidePanel>(
      '<nx-side-panel heading="Asystent" open width="360"></nx-side-panel>',
    );
    const onResize = vi.fn();
    panel.addEventListener('resize', onResize);
    const resizer = shadow<HTMLButtonElement>(panel, '[role="separator"]');
    resizer.focus();
    await userEvent.keyboard('{ArrowLeft}');
    expect(panel.width).toBe(376);
    await userEvent.keyboard('{ArrowRight}{ArrowRight}');
    expect(panel.width).toBe(344);
    await userEvent.keyboard('{End}');
    expect(panel.width).toBe(640);
    await userEvent.keyboard('{End}');
    await userEvent.keyboard('{Home}');
    expect(panel.width).toBe(280);
    await userEvent.keyboard('a');
    await panel.updateComplete;
    expect(resizer.getAttribute('aria-valuenow')).toBe('280');
    // ←, →, →, End, Home — drugi End nie zmienia szerokości, więc nie emituje zdarzenia.
    expect(onResize).toHaveBeenCalledTimes(5);
  });

  it('zmienia szerokość przeciąganiem uchwytu', async () => {
    const panel = await mount<NxSidePanel>(
      '<nx-side-panel heading="Asystent" open></nx-side-panel>',
    );
    const resizer = shadow<HTMLButtonElement>(panel, '[role="separator"]');
    const init = { pointerId: 1, bubbles: true } as const;
    resizer.setPointerCapture = () => undefined;
    resizer.dispatchEvent(new PointerEvent('pointerdown', { ...init, clientX: 500 }));
    resizer.dispatchEvent(new PointerEvent('pointermove', { ...init, clientX: 450 }));
    expect(panel.width).toBe(410);
    resizer.dispatchEvent(new PointerEvent('pointerup', { ...init, clientX: 450 }));
    resizer.dispatchEvent(new PointerEvent('pointermove', { ...init, clientX: 100 }));
    expect(panel.width).toBe(410);
  });

  it('zamyka się przyciskiem i jest nieaktywny (inert), gdy zamknięty', async () => {
    const panel = await mount<NxSidePanel>('<nx-side-panel heading="Chmura" open></nx-side-panel>');
    const onClose = vi.fn();
    panel.addEventListener('close', onClose);
    shadow<HTMLButtonElement>(panel, 'button[aria-label="Zamknij panel"]').click();
    await panel.updateComplete;
    expect(panel.open).toBe(false);
    expect(onClose).toHaveBeenCalled();
    expect(shadow(panel, 'aside').hasAttribute('inert')).toBe(true);
  });
});
