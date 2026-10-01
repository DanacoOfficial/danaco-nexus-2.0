import type { Meta, StoryObj } from '@storybook/react-vite';
import { useRef, useState } from 'react';
import {
  Button,
  Dialog,
  Menu,
  SidePanel,
  ToastProvider,
  useToast,
  type MenuHandle,
} from '@nexus/react';

const meta = { title: 'Komponenty/Nakładki' } satisfies Meta;
export default meta;
type Story = StoryObj<typeof meta>;

function DialogDemo() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button variant="danger" onClick={() => setOpen(true)}>
        Usuń plik
      </Button>
      <Dialog
        heading="Usunąć plik?"
        open={open}
        onClose={() => setOpen(false)}
        actions={
          <form method="dialog" style={{ display: 'flex', gap: 8 }}>
            <Button type="submit" value="cancel">
              Anuluj
            </Button>
            <Button type="submit" value="confirm" variant="danger">
              Usuń
            </Button>
          </form>
        }
      >
        Plik trafi do kosza na 30 dni.
      </Dialog>
    </>
  );
}
export const Dialog_: Story = { name: 'Dialog', render: () => <DialogDemo /> };

function MenuDemo() {
  const menu = useRef<MenuHandle>(null);
  const [last, setLast] = useState('—');
  return (
    <>
      <Button onClick={(event) => menu.current?.openAt(event.currentTarget)}>Akcje karty</Button>
      <p>Wybrano: {last}</p>
      <Menu
        ref={menu}
        label="Akcje karty"
        onSelect={setLast}
        items={[
          { value: 'reload', label: 'Odśwież', shortcut: 'Ctrl+R' },
          { value: 'pin', label: 'Przypnij' },
          { value: 'close', label: 'Zamknij', danger: true },
        ]}
      />
    </>
  );
}
export const MenuKontekstowe: Story = { render: () => <MenuDemo /> };

function PanelDemo() {
  const [open, setOpen] = useState(true);
  const [width, setWidth] = useState(360);
  return (
    <div style={{ display: 'flex', justifyContent: 'flex-end', height: 360, overflow: 'hidden' }}>
      {!open && <Button onClick={() => setOpen(true)}>Otwórz panel</Button>}
      <SidePanel
        heading="Asystent"
        open={open}
        width={width}
        onResize={setWidth}
        onClose={() => setOpen(false)}
      >
        Szerokość: {width} px. Zmień ją, przeciągając lewą krawędź albo strzałkami na uchwycie.
      </SidePanel>
    </div>
  );
}
export const PanelBoczny: Story = { render: () => <PanelDemo /> };

function ToastButtons() {
  const toast = useToast();
  return (
    <div style={{ display: 'flex', gap: 8 }}>
      <Button onClick={() => toast.show('Zapisano w kolekcji', 'success')}>Sukces</Button>
      <Button onClick={() => toast.show('Nie udało się wysłać pliku', 'danger')}>Błąd</Button>
    </div>
  );
}
export const Powiadomienia: Story = {
  render: () => (
    <ToastProvider>
      <ToastButtons />
    </ToastProvider>
  ),
};
