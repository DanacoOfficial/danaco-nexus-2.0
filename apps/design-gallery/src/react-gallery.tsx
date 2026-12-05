// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/react-gallery.tsx
// Responsibility:   Implements react-gallery.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Avatar,
  Badge,
  Button,
  Card,
  Checkbox,
  Dialog,
  EmptyState,
  OneTimeCodeField,
  PasswordField,
  Progress,
  Sheet,
  Switch,
  Table,
  Tabs,
  TextField,
  ToastProvider,
  useToast,
  type TableColumn,
} from "@nexus/design-react";
import "./react-gallery.css";

interface Message {
  id: string;
  sender: string;
  subject: string;
  size: number;
}

const MESSAGES: readonly Message[] = [
  { id: "1", sender: "Anna Kowalska", subject: "Umowa serwisowa do podpisu", size: 214 },
  { id: "2", sender: "Piotr Zieliński", subject: "Harmonogram wdrożenia", size: 87 },
  { id: "3", sender: "Ewa Maj", subject: "Faktura za wrzesień", size: 342 },
];

const COLUMNS: readonly TableColumn<Message>[] = [
  { key: "sender", label: "Nadawca", sortable: true, render: (row) => row.sender },
  { key: "subject", label: "Temat", render: (row) => row.subject },
  { key: "size", label: "Rozmiar (KB)", numeric: true, render: (row) => String(row.size) },
];

type Tab = "all" | "unread";

function ToastButton() {
  const toast = useToast();
  return (
    <Button
      variant="secondary"
      onClick={() => {
        toast.show({
          variant: "success",
          title: "Zapisano zmiany",
          description: "Ustawienia konta zostały zaktualizowane.",
        });
      }}
    >
      Pokaż powiadomienie
    </Button>
  );
}

function ButtonsSection({
  onOpenDialog,
  onOpenSheet,
}: {
  onOpenDialog: () => void;
  onOpenSheet: () => void;
}) {
  return (
    <section className="gallery__section" aria-label="Przyciski">
      <div className="gallery__row">
        <Button>Zapisz</Button>
        <Button variant="secondary">Anuluj</Button>
        <Button variant="danger">Usuń</Button>
        <Button variant="ai">Zapytaj asystenta</Button>
        <Button loading loadingLabel="Zapisuję">
          Zapisz
        </Button>
        <Button disabled disabledReason="Uzupełnij wymagane pola.">
          Wyślij
        </Button>
      </div>
      <div className="gallery__row">
        <Button onClick={onOpenDialog}>Otwórz okno</Button>
        <Button variant="secondary" onClick={onOpenSheet}>
          Otwórz panel
        </Button>
        <ToastButton />
      </div>
    </section>
  );
}

function FormSection() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [notifications, setNotifications] = useState(true);
  const [terms, setTerms] = useState(false);
  return (
    <section className="gallery__section" aria-label="Pola formularza">
      <TextField label="Adres e-mail" type="email" value={email} onChange={setEmail} />
      <PasswordField label="Hasło" value={password} onChange={setPassword} />
      <OneTimeCodeField label="Kod weryfikacyjny" value={code} onChange={setCode} />
      <Switch label="Powiadomienia e-mail" checked={notifications} onChange={setNotifications} />
      <Checkbox label="Akceptuję regulamin" checked={terms} onChange={setTerms} />
    </section>
  );
}

function DataSection() {
  const [tab, setTab] = useState<Tab>("all");
  return (
    <section className="gallery__section" aria-label="Dane">
      <Tabs
        label="Widok wiadomości"
        items={[
          { value: "all", label: "Wszystkie", count: 3 },
          { value: "unread", label: "Nieprzeczytane" },
        ]}
        value={tab}
        onChange={setTab}
      />
      <Table
        label="Wiadomości"
        columns={COLUMNS}
        rows={tab === "all" ? MESSAGES : []}
        rowId={(row) => row.id}
        empty={
          <EmptyState title="Brak wiadomości" description="Nowe wiadomości pojawią się tutaj." />
        }
      />
      <div className="gallery__row">
        <Avatar name="Anna Kowalska" />
        <Badge tone="success">Aktywne</Badge>
        <Badge tone="warning">Oczekuje</Badge>
        <Badge tone="ai">Asystent</Badge>
      </div>
      <Progress value={0.6} label="Wysyłanie plików" valueText="60%" />
      <Card header={<strong>Podsumowanie konta</strong>}>
        <span>Masz trzy nowe wiadomości i jedno zaproszenie do kalendarza.</span>
      </Card>
    </section>
  );
}

function Gallery() {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [theme, setTheme] = useState("");
  const applyTheme = (value: string) => {
    setTheme(value);
    if (value) document.documentElement.dataset["theme"] = value;
    else delete document.documentElement.dataset["theme"];
  };

  return (
    <main className="gallery">
      <header className="gallery__row">
        <h1 style={{ font: "var(--nx-text-style-title)", margin: 0 }}>Komponenty React Nexusa</h1>
        <Button
          variant="ghost"
          onClick={() => {
            applyTheme(theme === "dark" ? "light" : "dark");
          }}
        >
          {theme === "dark" ? "Motyw jasny" : "Motyw ciemny"}
        </Button>
      </header>

      <ButtonsSection
        onOpenDialog={() => {
          setDialogOpen(true);
        }}
        onOpenSheet={() => {
          setSheetOpen(true);
        }}
      />
      <FormSection />
      <DataSection />

      <Dialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        variant="destructive"
        title="Usunąć wiadomość?"
        description="Wiadomość zostanie przeniesiona do kosza i będzie dostępna przez 30 dni."
        confirmLabel="Usuń"
        onConfirm={() => {
          setDialogOpen(false);
        }}
      />
      <Sheet open={sheetOpen} onOpenChange={setSheetOpen} title="Szczegóły wiadomości">
        <p>Nadawca: Anna Kowalska. Temat: Umowa serwisowa do podpisu.</p>
      </Sheet>
    </main>
  );
}

const root = document.querySelector("#root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <ToastProvider>
        <Gallery />
      </ToastProvider>
    </StrictMode>,
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
