import { describe, expect, it, vi } from 'vitest';
import { render } from 'vitest-browser-react';
import { userEvent } from 'vitest/browser';
import { act, createRef, useState } from 'react';
import {
  Dialog,
  Menu,
  SidePanel,
  Tabs,
  ToastProvider,
  useToast,
  type MenuHandle,
} from '../src/index.ts';

describe('Dialog', () => {
  function Harness({ onClose }: { onClose: (value: string) => void }) {
    const [open, setOpen] = useState(false);
    return (
      <>
        <button onClick={() => setOpen(true)}>Otwórz</button>
        <button onClick={() => setOpen(false)}>Zamknij z zewnątrz</button>
        <Dialog
          heading="Usunąć?"
          open={open}
          onClose={(value) => {
            setOpen(false);
            onClose(value);
          }}
          actions={
            <form method="dialog">
              <button value="confirm">Tak</button>
            </form>
          }
        >
          Treść
        </Dialog>
      </>
    );
  }

  it('otwiera modalnie, zamyka przyciskiem formularza i Escape', async () => {
    const onClose = vi.fn();
    const screen = await render(<Harness onClose={onClose} />);
    await userEvent.click(screen.getByText('Otwórz'));
    const dialog = screen.container.querySelector('dialog') as HTMLDialogElement;
    expect(dialog.matches(':modal')).toBe(true);
    expect(dialog.getAttribute('aria-labelledby')).toBe(dialog.querySelector('h2')?.id);
    await userEvent.click(screen.getByText('Tak'));
    await vi.waitFor(() => expect(onClose).toHaveBeenCalledWith('confirm'));
    await userEvent.click(screen.getByText('Otwórz'));
    await userEvent.keyboard('{Escape}');
    await vi.waitFor(() => expect(onClose).toHaveBeenCalledTimes(2));
  });

  it('zamyka się, gdy właściwość open zmieni się na false', async () => {
    const onClose = vi.fn();
    const screen = await render(<Harness onClose={onClose} />);
    await userEvent.click(screen.getByText('Otwórz'));
    const dialog = screen.container.querySelector('dialog') as HTMLDialogElement;
    (screen.getByText('Zamknij z zewnątrz').element() as HTMLButtonElement).click();
    await vi.waitFor(() => expect(dialog.open).toBe(false));
  });
});

describe('Menu', () => {
  const items = [
    { value: 'reload', label: 'Odśwież', shortcut: 'Ctrl+R' },
    { value: 'pin', label: 'Przypnij', disabled: true },
    { value: 'close', label: 'Zamknij', danger: true },
  ];

  async function setup() {
    const ref = createRef<MenuHandle>();
    const onSelect = vi.fn();
    const screen = await render(
      <>
        <button id="anchor">Więcej</button>
        <Menu ref={ref} label="Akcje" items={items} onSelect={onSelect} />
      </>,
    );
    const menu = ref.current as MenuHandle;
    const anchor = screen.container.querySelector('#anchor') as HTMLButtonElement;
    return { menu, anchor, onSelect, screen };
  }

  const focused = () => (document.activeElement as HTMLElement).textContent;

  it('nawiguje klawiaturą z pominięciem wyłączonych i wybiera Enterem', async () => {
    const { menu, anchor, onSelect } = await setup();
    menu.openAt(anchor);
    expect(menu.isOpen).toBe(true);
    expect(focused()).toContain('Odśwież');
    await userEvent.keyboard('{ArrowDown}');
    expect(focused()).toBe('Zamknij');
    await userEvent.keyboard('{ArrowDown}');
    expect(focused()).toContain('Odśwież');
    await userEvent.keyboard('{End}');
    await userEvent.keyboard('{Enter}');
    expect(onSelect).toHaveBeenCalledWith('close');
    expect(menu.isOpen).toBe(false);
    expect(document.activeElement).toBe(anchor);
  });

  it('zamyka się Escape i Tab, ignoruje wyłączone i inne klawisze', async () => {
    const { menu, onSelect, screen } = await setup();
    menu.openAt({ x: 10, y: 20 });
    await userEvent.keyboard('q');
    expect(menu.isOpen).toBe(true);
    (screen.getByText('Przypnij').element() as HTMLButtonElement).click();
    expect(onSelect).not.toHaveBeenCalled();
    await userEvent.keyboard('{Escape}');
    expect(menu.isOpen).toBe(false);
    menu.openAt({ x: 10, y: 20 });
    await userEvent.keyboard('{Tab}');
    expect(menu.isOpen).toBe(false);
    menu.close();
  });

  it('wybiera kliknięciem; Enter bez aktywnej pozycji nic nie robi', async () => {
    const { menu, anchor, onSelect, screen } = await setup();
    menu.openAt(anchor);
    const surface = screen.container.querySelector('[role="menu"]') as HTMLElement;
    surface.tabIndex = -1;
    surface.focus();
    await userEvent.keyboard('{Enter}');
    expect(onSelect).not.toHaveBeenCalled();
    // Tekst pozycji to „Odśwież” + skrót w osobnym <span>, więc szukamy po roli, nie po całym tekście.
    (screen.container.querySelector('[role="menuitem"]') as HTMLButtonElement).click();
    expect(onSelect).toHaveBeenCalledWith('reload');
  });
});

describe('Tabs', () => {
  function Harness({ initial }: { initial: string }) {
    const [selected, setSelected] = useState(initial);
    return (
      <Tabs
        label="Ustawienia"
        selected={selected}
        onChange={setSelected}
        tabs={[
          { id: 'general', label: 'Ogólne' },
          { id: 'sync', label: 'Synchronizacja' },
        ]}
      >
        {(id) => <p>Panel {id}</p>}
      </Tabs>
    );
  }

  it('wybiera pierwszą kartę dla nieznanego wyboru i przełącza strzałkami', async () => {
    const screen = await render(<Harness initial="nope" />);
    const general = screen.container.querySelector('#tab-general') as HTMLButtonElement;
    expect(general.getAttribute('aria-selected')).toBe('true');
    expect(screen.container.querySelector('[role="tabpanel"]')?.textContent).toBe('Panel general');
    general.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.container.querySelector('#tab-sync')?.getAttribute('aria-selected')).toBe('true');
    expect(document.activeElement?.id).toBe('tab-sync');
    expect(screen.container.querySelector('[role="tabpanel"]')?.getAttribute('data-entering')).toBe(
      '',
    );
    await userEvent.keyboard('x');
    (screen.container.querySelector('#tab-sync') as HTMLButtonElement).click();
    (screen.container.querySelector('#tab-general') as HTMLButtonElement).click();
    await vi.waitFor(() =>
      expect(screen.container.querySelector('[role="tabpanel"]')?.textContent).toBe(
        'Panel general',
      ),
    );
  });

  it('bez kart pozostaje pusty', async () => {
    const onChange = vi.fn();
    const screen = await render(
      <Tabs label="Puste" selected="" onChange={onChange} tabs={[]}>
        {() => null}
      </Tabs>,
    );
    (screen.container.querySelector('[role="tablist"]') as HTMLElement).dispatchEvent(
      new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }),
    );
    expect(onChange).not.toHaveBeenCalled();
  });
});

describe('ToastProvider', () => {
  function Trigger() {
    const toast = useToast();
    return (
      <>
        <button onClick={() => toast.show('Zapisano', 'success')}>ok</button>
        <button onClick={() => toast.show('Błąd', 'danger')}>błąd</button>
        <button onClick={() => toast.show('Info')}>info</button>
      </>
    );
  }

  it('pokazuje, zamyka i wygasza komunikaty poza błędami', async () => {
    const screen = await render(
      <ToastProvider duration={200}>
        <Trigger />
      </ToastProvider>,
    );
    // Sztuczne zegary: wygaszanie zależy tylko od advanceTimersByTime, nie od obciążenia maszyny testowej.
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    try {
      act(() => {
        for (const label of ['ok', 'błąd', 'info'])
          (screen.getByText(label).element() as HTMLButtonElement).click();
      });
      expect(screen.container.querySelectorAll('.nx-toast').length).toBe(3);
      act(() => {
        vi.advanceTimersByTime(199);
      });
      expect(screen.container.querySelectorAll('.nx-toast').length).toBe(3);
      act(() => {
        vi.advanceTimersByTime(1);
      });
      expect(screen.container.querySelectorAll('.nx-toast').length).toBe(1);
    } finally {
      vi.useRealTimers();
    }
    expect(screen.container.querySelector('.nx-toast')?.getAttribute('data-tone')).toBe('danger');
    (screen.container.querySelector('.nx-toast button') as HTMLButtonElement).click();
    await vi.waitFor(() => expect(screen.container.querySelectorAll('.nx-toast').length).toBe(0));
  });

  it('czyści liczniki przy odmontowaniu i wymaga providera', async () => {
    const screen = await render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByText('ok'));
    await screen.unmount();
    await expect(render(<Trigger />)).rejects.toThrow('useToast wymaga <ToastProvider>');
  });
});

describe('SidePanel', () => {
  function Harness({ onClose }: { onClose: () => void }) {
    const [width, setWidth] = useState(360);
    return (
      <SidePanel heading="Asystent" open width={width} onResize={setWidth} onClose={onClose}>
        Treść
      </SidePanel>
    );
  }

  it('zmienia szerokość klawiaturą i przeciąganiem w granicach', async () => {
    const onClose = vi.fn();
    const screen = await render(<Harness onClose={onClose} />);
    const resizer = screen.container.querySelector('[role="separator"]') as HTMLButtonElement;
    resizer.focus();
    await userEvent.keyboard('{ArrowLeft}');
    expect(resizer.getAttribute('aria-valuenow')).toBe('376');
    await userEvent.keyboard('{ArrowRight}');
    await userEvent.keyboard('{End}');
    expect(resizer.getAttribute('aria-valuenow')).toBe('640');
    await userEvent.keyboard('{End}');
    await userEvent.keyboard('{Home}');
    expect(resizer.getAttribute('aria-valuenow')).toBe('280');
    await userEvent.keyboard('z');
    resizer.setPointerCapture = () => undefined;
    const init = { pointerId: 1, bubbles: true } as const;
    resizer.dispatchEvent(new PointerEvent('pointerdown', { ...init, clientX: 600 }));
    resizer.dispatchEvent(new PointerEvent('pointermove', { ...init, clientX: 500 }));
    await vi.waitFor(() => expect(resizer.getAttribute('aria-valuenow')).toBe('380'));
    resizer.dispatchEvent(new PointerEvent('pointerup', { ...init, clientX: 500 }));
    resizer.dispatchEvent(new PointerEvent('pointermove', { ...init, clientX: 0 }));
    expect(resizer.getAttribute('aria-valuenow')).toBe('380');
    await userEvent.click(screen.getByRole('button', { name: 'Zamknij panel' }));
    expect(onClose).toHaveBeenCalled();
  });

  it('zamknięty panel jest nieaktywny', async () => {
    const screen = await render(
      <SidePanel
        heading="Chmura"
        open={false}
        width={300}
        onResize={() => undefined}
        onClose={() => undefined}
      />,
    );
    const aside = screen.container.querySelector('aside') as HTMLElement;
    expect(aside.inert).toBe(true);
    expect(aside.hasAttribute('data-open')).toBe(false);
  });
});
