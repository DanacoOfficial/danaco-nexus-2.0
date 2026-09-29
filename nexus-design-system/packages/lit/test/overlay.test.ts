import { afterEach, describe, expect, it, vi } from 'vitest';
import { userEvent } from 'vitest/browser';
import { cleanup, mount, shadow } from './setup.ts';
import type { NxDialog, NxMenu, NxMenuItem, NxTabs } from '../src/index.ts';

afterEach(cleanup);

const activeItemValue = (menu: NxMenu) =>
  menu.items.find((item) => item.matches(':focus-within'))?.value;

describe('nx-dialog', () => {
  it('otwiera się modalnie, zamyka Escape i zgłasza returnValue', async () => {
    const dialog = await mount<NxDialog>(
      '<nx-dialog heading="Usunąć plik?">Treść<button slot="actions">OK</button></nx-dialog>',
    );
    const onClose = vi.fn();
    dialog.addEventListener('close', onClose);
    dialog.show();
    await dialog.updateComplete;
    const native = shadow<HTMLDialogElement>(dialog, 'dialog');
    expect(native.open).toBe(true);
    expect(native.matches(':modal')).toBe(true);
    expect(shadow(dialog, '#title').textContent).toBe('Usunąć plik?');
    await userEvent.keyboard('{Escape}');
    await vi.waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
    expect(dialog.open).toBe(false);
  });

  it('zamyka się metodą close z wartością i przez zmianę właściwości open', async () => {
    const dialog = await mount<NxDialog>('<nx-dialog heading="T" open></nx-dialog>');
    const onClose = vi.fn();
    dialog.addEventListener('close', onClose);
    dialog.close('confirm');
    await vi.waitFor(() => expect(onClose).toHaveBeenCalled());
    expect((onClose.mock.calls[0]?.[0] as CustomEvent).detail.returnValue).toBe('confirm');
    dialog.close('again');
    dialog.open = true;
    await dialog.updateComplete;
    dialog.open = false;
    await dialog.updateComplete;
    expect(dialog.dialog.open).toBe(false);
    dialog.heading = 'Zmiana bez open';
    await dialog.updateComplete;
    expect(dialog.dialog.open).toBe(false);
  });
});

describe('nx-menu', () => {
  const markup = `<div>
    <button id="anchor">Więcej</button>
    <nx-menu label="Akcje karty">
      <nx-menu-item value="reload" shortcut="Ctrl+R">Odśwież</nx-menu-item>
      <nx-menu-item value="pin" disabled>Przypnij</nx-menu-item>
      <nx-menu-item value="close" danger>Zamknij</nx-menu-item>
    </nx-menu>
  </div>`;

  async function setup() {
    const root = await mount<HTMLDivElement>(markup);
    const menu = root.querySelector('nx-menu') as NxMenu;
    await Promise.all([menu, ...menu.items].map((element) => element.updateComplete));
    return { menu, anchor: root.querySelector('#anchor') as HTMLButtonElement };
  }

  it('otwiera się przy kotwicy z fokusem na pierwszej aktywnej pozycji', async () => {
    const { menu, anchor } = await setup();
    await menu.openAt(anchor);
    expect(menu.isOpen).toBe(true);
    expect(shadow(menu, '[role="menu"]').getAttribute('aria-label')).toBe('Akcje karty');
    expect(activeItemValue(menu)).toBe('reload');
    expect(shadow(menu.items[0] as NxMenuItem, '.nx-menu__shortcut').textContent).toBe('Ctrl+R');
    expect(shadow(menu.items[2] as NxMenuItem, 'button').hasAttribute('data-danger')).toBe(true);
  });

  it('nawiguje strzałkami z pominięciem wyłączonych pozycji i wybiera Enterem', async () => {
    const { menu, anchor } = await setup();
    const onSelect = vi.fn();
    menu.addEventListener('select', onSelect);
    await menu.openAt(anchor);
    await userEvent.keyboard('{ArrowDown}');
    expect(activeItemValue(menu)).toBe('close');
    await userEvent.keyboard('{ArrowDown}');
    expect(activeItemValue(menu)).toBe('reload');
    await userEvent.keyboard('{ArrowUp}');
    expect(activeItemValue(menu)).toBe('close');
    await userEvent.keyboard('{Home}');
    expect(activeItemValue(menu)).toBe('reload');
    await userEvent.keyboard('{End}');
    await userEvent.keyboard('{Enter}');
    expect((onSelect.mock.calls[0]?.[0] as CustomEvent).detail.value).toBe('close');
    expect(menu.isOpen).toBe(false);
    expect(document.activeElement).toBe(anchor);
  });

  it('zamyka się Escape i Tab, ignoruje inne klawisze i wyłączone pozycje', async () => {
    const { menu } = await setup();
    const onSelect = vi.fn();
    menu.addEventListener('select', onSelect);
    await menu.openAt({ x: 40, y: 50 });
    expect(shadow<HTMLElement>(menu, '.nx-menu').style.top).toBe('50px');
    await userEvent.keyboard('a');
    expect(menu.isOpen).toBe(true);
    shadow<HTMLButtonElement>(menu.items[1] as NxMenuItem, 'button').click();
    expect(onSelect).not.toHaveBeenCalled();
    await userEvent.keyboard('{Escape}');
    expect(menu.isOpen).toBe(false);
    await menu.openAt({ x: 0, y: 0 });
    await userEvent.keyboard('{Tab}');
    expect(menu.isOpen).toBe(false);
    menu.close();
  });

  it('wybiera pozycję kliknięciem i ignoruje kliknięcie poza pozycjami', async () => {
    const { menu, anchor } = await setup();
    const onSelect = vi.fn();
    menu.addEventListener('select', onSelect);
    await menu.openAt(anchor);
    shadow<HTMLElement>(menu, '.nx-menu').click();
    expect(onSelect).not.toHaveBeenCalled();
    shadow<HTMLButtonElement>(menu.items[0] as NxMenuItem, 'button').click();
    expect((onSelect.mock.calls[0]?.[0] as CustomEvent).detail.value).toBe('reload');
  });

  it('bez fokusu na pozycji Enter nie wybiera niczego, a strzałka ustawia pierwszą', async () => {
    const { menu, anchor } = await setup();
    const onSelect = vi.fn();
    menu.addEventListener('select', onSelect);
    await menu.openAt(anchor);
    shadow<HTMLElement>(menu, '.nx-menu').setAttribute('tabindex', '-1');
    shadow<HTMLElement>(menu, '.nx-menu').focus();
    await userEvent.keyboard('{Enter}');
    expect(onSelect).not.toHaveBeenCalled();
    await userEvent.keyboard('{ArrowDown}');
    expect(activeItemValue(menu)).toBe('reload');
  });
});

describe('nx-tabs', () => {
  async function setup(selected = '') {
    const tabs = await mount<NxTabs>(
      `<nx-tabs label="Ustawienia" selected="${selected}"><p slot="general">Ogólne</p><p slot="privacy">Prywatność</p><p slot="sync">Sync</p></nx-tabs>`,
    );
    tabs.tabs = [
      { id: 'general', label: 'Ogólne' },
      { id: 'privacy', label: 'Prywatność' },
      { id: 'sync', label: 'Synchronizacja' },
    ];
    await tabs.updateComplete;
    return tabs;
  }

  it('wybiera pierwszą kartę, gdy wybór jest pusty lub nieznany', async () => {
    const tabs = await setup('unknown');
    expect(shadow(tabs, '#tab-general').getAttribute('aria-selected')).toBe('true');
    expect(shadow(tabs, '#tab-general').getAttribute('tabindex')).toBe('0');
    expect(shadow(tabs, '#tab-privacy').getAttribute('tabindex')).toBe('-1');
    expect(shadow(tabs, '[role="tabpanel"]').getAttribute('aria-labelledby')).toBe('tab-general');
  });

  it('przełącza kliknięciem i strzałkami, animując nowy panel', async () => {
    const tabs = await setup('general');
    const onChange = vi.fn();
    tabs.addEventListener('change', onChange);
    shadow<HTMLButtonElement>(tabs, '#tab-sync').click();
    await tabs.updateComplete;
    expect(tabs.selected).toBe('sync');
    expect(shadow(tabs, '[role="tabpanel"]').hasAttribute('data-entering')).toBe(true);
    shadow<HTMLButtonElement>(tabs, '#tab-sync').focus();
    await userEvent.keyboard('{ArrowRight}');
    await tabs.updateComplete;
    expect(tabs.selected).toBe('general');
    await vi.waitFor(() => expect(tabs.shadowRoot?.activeElement?.id).toBe('tab-general'));
    await userEvent.keyboard('{End}');
    await tabs.updateComplete;
    expect(tabs.selected).toBe('sync');
    await userEvent.keyboard('x');
    shadow<HTMLButtonElement>(tabs, '#tab-sync').click();
    expect(onChange).toHaveBeenCalledTimes(3);
  });

  it('bez kart nie reaguje na klawiaturę', async () => {
    const tabs = await mount<NxTabs>('<nx-tabs></nx-tabs>');
    shadow<HTMLElement>(tabs, '[role="tablist"]').dispatchEvent(
      new KeyboardEvent('keydown', { key: 'ArrowRight' }),
    );
    expect(tabs.selected).toBe('');
  });
});
