import { createRoot } from 'react-dom/client';
import { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { allComponentCss } from '@nexus/styles';
import {
  Avatar,
  Badge,
  Button,
  Card,
  Checkbox,
  Dialog,
  EmptyState,
  Menu,
  Progress,
  SidePanel,
  Spinner,
  Switch,
  Tabs,
  TextField,
  ToastProvider,
  useToast,
  type MenuHandle,
} from '@nexus/react';
import { applyTheme } from './theme.ts';

applyTheme();
const componentStyles = document.createElement('style');
componentStyles.textContent = allComponentCss;
document.head.append(componentStyles);

const icon = (
  <svg viewBox="0 0 16 16" aria-hidden="true">
    <circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" strokeWidth="1.6" />
    <path d="M10.5 10.5L14 14" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
  </svg>
);
const noop = () => undefined;

function InitialToasts() {
  const toast = useToast();
  const shown = useRef(false);
  useEffect(() => {
    if (shown.current) return;
    shown.current = true;
    toast.show('Zapisano w kolekcji', 'success');
    toast.show('Nie udało się wysłać pliku', 'danger');
  }, [toast]);
  return null;
}

function Gallery() {
  const [tab, setTab] = useState('general');
  const [dialogOpen, setDialogOpen] = useState(false);
  const menu = useRef<MenuHandle>(null);
  useEffect(() => {
    Object.assign(window, {
      openDialog: () => flushSync(() => setDialogOpen(true)),
      openMenu: () => menu.current?.openAt({ x: 24, y: 24 }),
    });
    document.body.dataset.ready = 'true';
  }, []);
  return (
    <>
      <section className="specimen" data-specimen="buttons">
        <h2>Przyciski</h2>
        <Button variant="primary">Zapisz</Button>
        <Button variant="secondary">Anuluj</Button>
        <Button variant="ghost">Więcej</Button>
        <Button variant="danger">Usuń</Button>
        <Button variant="primary" disabled>
          Wyłączony
        </Button>
        <Button variant="secondary" size="small">
          Mały
        </Button>
        <Button variant="primary" size="large">
          Duży
        </Button>
        <Button variant="secondary" iconOnly label="Szukaj">
          {icon}
        </Button>
      </section>
      <section className="specimen" data-specimen="fields">
        <h2>Pola</h2>
        <TextField
          label="Adres e-mail"
          hint="Na ten adres wyślemy link"
          placeholder="jan@example.com"
        />
        <TextField
          label="Hasło"
          type="password"
          defaultValue="sekret"
          error="Hasło jest za krótkie"
        />
      </section>
      <section className="specimen" data-specimen="toggles">
        <h2>Przełączniki</h2>
        <Switch label="Synchronizacja" checked={false} onChange={noop} />
        <Switch label="Tryb lokalny" checked onChange={noop} />
        <Checkbox label="Zapamiętaj" checked={false} onChange={noop} />
        <Checkbox label="Zgoda" checked onChange={noop} />
        <Switch label="Niedostępne" checked={false} onChange={noop} disabled />
      </section>
      <section className="specimen" data-specimen="cards">
        <h2>Karty</h2>
        <Card heading="Kolekcja: Podróże">12 stron · zaktualizowano dziś</Card>
        <Card heading="Workspace: Projekt" interactive>
          5 kart w 2 grupach
        </Card>
      </section>
      <section className="specimen" data-specimen="tabs">
        <h2>Karty ustawień</h2>
        <Tabs
          label="Ustawienia"
          selected={tab}
          onChange={setTab}
          tabs={[
            { id: 'general', label: 'Ogólne' },
            { id: 'privacy', label: 'Prywatność' },
            { id: 'sync', label: 'Synchronizacja' },
          ]}
        >
          {(id) =>
            ({
              general: <p>Ustawienia ogólne przeglądarki.</p>,
              privacy: <p>Prywatność.</p>,
              sync: <p>Synchronizacja.</p>,
            })[id]
          }
        </Tabs>
      </section>
      <section className="specimen" data-specimen="feedback">
        <h2>Informacja zwrotna</h2>
        <Progress label="Wysyłanie pliku" value={40} />
        <Badge>Nowe</Badge>
        <Badge tone="success">Zsynchronizowano</Badge>
        <Badge tone="warning">Wstrzymano</Badge>
        <Badge tone="danger">Błąd</Badge>
        <Avatar name="Anna Kowalska" />
        <Avatar name="Jan Nowak" size="large" />
        <Spinner />
        <EmptyState
          heading="Brak pobranych plików"
          description="Pobrane pliki pojawią się tutaj."
        />
      </section>
      <section
        className="specimen"
        data-specimen="side-panel"
        style={{ height: 260, justifyContent: 'flex-end', padding: 0, overflow: 'hidden' }}
      >
        <SidePanel heading="Asystent" open width={320} onResize={noop} onClose={noop}>
          Zapytaj o bieżącą stronę.
        </SidePanel>
      </section>
      <section className="specimen toast-stage" data-specimen="toasts">
        <h2>Powiadomienia</h2>
        <ToastProvider>
          <InitialToasts />
        </ToastProvider>
      </section>
      <Dialog
        heading="Usunąć plik?"
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        actions={<Button variant="danger">Usuń</Button>}
      >
        Plik trafi do kosza na 30 dni.
      </Dialog>
      <Menu
        ref={menu}
        label="Akcje karty"
        onSelect={noop}
        items={[
          { value: 'reload', label: 'Odśwież', shortcut: 'Ctrl+R' },
          { value: 'pin', label: 'Przypnij', disabled: true },
          { value: 'close', label: 'Zamknij', danger: true },
        ]}
      />
    </>
  );
}

createRoot(document.getElementById('root') as HTMLElement).render(<Gallery />);
