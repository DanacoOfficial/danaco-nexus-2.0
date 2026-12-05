// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/lit-gallery.ts
// Responsibility:   Implements lit-gallery.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, render, type TemplateResult } from "lit";
import {
  announce,
  type NxToastRegion,
  type SwitchChangeDetail,
  type TableColumn,
  type TabItem,
} from "@nexus/design-lit";
import "./lit-gallery.css";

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

const TABS: readonly TabItem[] = [
  { value: "all", label: "Wszystkie", count: 3 },
  { value: "unread", label: "Nieprzeczytane" },
];

interface State {
  dialogOpen: boolean;
  sheetOpen: boolean;
  tab: string;
  theme: string;
}

const state: State = { dialogOpen: false, sheetOpen: false, tab: "all", theme: "" };

function update(patch: Partial<State>): void {
  Object.assign(state, patch);
  if (state.theme) document.documentElement.dataset["theme"] = state.theme;
  else delete document.documentElement.dataset["theme"];
  draw();
}

function toast(): void {
  const region = document.querySelector<NxToastRegion>("nx-toast-region");
  region?.show({
    variant: "success",
    title: "Zapisano zmiany",
    description: "Ustawienia konta zostały zaktualizowane.",
  });
  announce("Zapisano zmiany");
}

function buttons(): TemplateResult {
  return html`<section class="gallery__section" aria-label="Przyciski">
    <div class="gallery__row">
      <nx-button variant="primary">Zapisz</nx-button>
      <nx-button variant="secondary">Anuluj</nx-button>
      <nx-button variant="danger">Usuń</nx-button>
      <nx-button variant="ai">Zapytaj asystenta</nx-button>
      <nx-button variant="primary" loading loading-label="Zapisuję">Zapisz</nx-button>
      <nx-button disabled disabled-reason="Uzupełnij wymagane pola.">Wyślij</nx-button>
    </div>
    <div class="gallery__row">
      <nx-button
        variant="primary"
        @click=${() => {
          update({ dialogOpen: true });
        }}
        >Otwórz okno</nx-button
      >
      <nx-button
        @click=${() => {
          update({ sheetOpen: true });
        }}
        >Otwórz panel</nx-button
      >
      <nx-button @click=${toast}>Pokaż powiadomienie</nx-button>
      <nx-menu
        label="Więcej działań"
        .items=${[
          { id: "copy", label: "Kopiuj", icon: "copy", shortcut: ["Ctrl", "C"] },
          { id: "share", label: "Udostępnij", icon: "share" },
          { type: "separator" },
          { id: "delete", label: "Usuń", icon: "delete", destructive: true },
        ]}
      >
        <nx-button slot="trigger" icon-end="chevron-down">Więcej</nx-button>
      </nx-menu>
    </div>
  </section>`;
}

function fields(): TemplateResult {
  return html`<section class="gallery__section" aria-label="Pola formularza">
    <nx-text-field label="Adres e-mail" type="email" autocomplete="username"></nx-text-field>
    <nx-password-field label="Hasło"></nx-password-field>
    <nx-one-time-code-field label="Kod weryfikacyjny"></nx-one-time-code-field>
    <nx-switch
      label="Powiadomienia e-mail"
      checked
      @nx-change=${(event: CustomEvent<SwitchChangeDetail>) => {
        event.detail.waitUntil(new Promise((resolve) => setTimeout(resolve, 200)));
      }}
    ></nx-switch>
    <nx-checkbox label="Akceptuję regulamin"></nx-checkbox>
  </section>`;
}

function data(): TemplateResult {
  const rows = state.tab === "all" ? MESSAGES : [];
  return html`<section class="gallery__section" aria-label="Dane">
    <nx-tabs
      label="Widok wiadomości"
      .items=${TABS}
      .value=${state.tab}
      @nx-change=${(event: CustomEvent<string>) => {
        update({ tab: event.detail });
      }}
    ></nx-tabs>
    <nx-table label="Wiadomości" .columns=${COLUMNS} .rows=${rows}>
      <nx-empty-state
        slot="empty"
        heading="Brak wiadomości"
        description="Nowe wiadomości pojawią się tutaj."
      ></nx-empty-state>
    </nx-table>
    <div class="gallery__row">
      <nx-avatar name="Anna Kowalska"></nx-avatar>
      <nx-badge tone="success">Aktywne</nx-badge>
      <nx-badge tone="warning">Oczekuje</nx-badge>
      <nx-badge tone="ai">Asystent</nx-badge>
    </div>
    <nx-progress value="0.6" label="Wysyłanie plików" value-text="60%"></nx-progress>
    <nx-card>
      <strong slot="header">Podsumowanie konta</strong>
      <span>Masz trzy nowe wiadomości i jedno zaproszenie do kalendarza.</span>
    </nx-card>
  </section>`;
}

function overlays(): TemplateResult {
  return html`<nx-dialog
      heading="Usunąć wiadomość?"
      description="Wiadomość zostanie przeniesiona do kosza i będzie dostępna przez 30 dni."
      variant="destructive"
      confirmable
      confirm-label="Usuń"
      ?open=${state.dialogOpen}
      @nx-open-change=${() => {
        update({ dialogOpen: false });
      }}
      @nx-confirm=${() => {
        update({ dialogOpen: false });
      }}
    ></nx-dialog>
    <nx-sheet
      heading="Szczegóły wiadomości"
      ?open=${state.sheetOpen}
      @nx-open-change=${() => {
        update({ sheetOpen: false });
      }}
    >
      <p>Nadawca: Anna Kowalska. Temat: Umowa serwisowa do podpisu.</p>
    </nx-sheet>`;
}

function draw(): void {
  const root = document.querySelector<HTMLElement>("#root");
  if (!root) return;
  render(
    html`<main class="gallery">
        <header class="gallery__row">
          <h1 class="gallery__title">Elementy Lit Nexusa</h1>
          <nx-button
            variant="ghost"
            @click=${() => {
              update({ theme: state.theme === "dark" ? "light" : "dark" });
            }}
            >${state.theme === "dark" ? "Motyw jasny" : "Motyw ciemny"}</nx-button
          >
        </header>
        ${buttons()}${fields()}${data()}
      </main>
      <nx-toast-region></nx-toast-region>
      <nx-announcer></nx-announcer>
      ${overlays()}`,
    root,
  );
}

draw();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
