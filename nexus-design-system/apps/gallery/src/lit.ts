import { html, render } from 'lit';
import {
  defineNexusElements,
  type NxDialog,
  type NxMenu,
  type NxTabs,
  type NxToastRegion,
} from '@nexus/lit';
import { applyTheme } from './theme.ts';

applyTheme();
defineNexusElements();

const icon = html`<svg viewBox="0 0 16 16" aria-hidden="true">
  <circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" stroke-width="1.6" />
  <path d="M10.5 10.5L14 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
</svg>`;

render(
  html`
    <section class="specimen" data-specimen="buttons">
      <h2>Przyciski</h2>
      <nx-button variant="primary">Zapisz</nx-button>
      <nx-button variant="secondary">Anuluj</nx-button>
      <nx-button variant="ghost">Więcej</nx-button>
      <nx-button variant="danger">Usuń</nx-button>
      <nx-button variant="primary" disabled>Wyłączony</nx-button>
      <nx-button variant="secondary" size="small">Mały</nx-button>
      <nx-button variant="primary" size="large">Duży</nx-button>
      <nx-button variant="secondary" icon-only label="Szukaj">${icon}</nx-button>
    </section>
    <section class="specimen" data-specimen="fields">
      <h2>Pola</h2>
      <nx-text-field
        label="Adres e-mail"
        hint="Na ten adres wyślemy link"
        placeholder="jan@example.com"
      ></nx-text-field>
      <nx-text-field
        label="Hasło"
        type="password"
        value="sekret"
        error="Hasło jest za krótkie"
      ></nx-text-field>
    </section>
    <section class="specimen" data-specimen="toggles">
      <h2>Przełączniki</h2>
      <nx-switch label="Synchronizacja"></nx-switch>
      <nx-switch label="Tryb lokalny" checked></nx-switch>
      <nx-checkbox label="Zapamiętaj"></nx-checkbox>
      <nx-checkbox label="Zgoda" checked></nx-checkbox>
      <nx-switch label="Niedostępne" disabled></nx-switch>
    </section>
    <section class="specimen" data-specimen="cards">
      <h2>Karty</h2>
      <nx-card heading="Kolekcja: Podróże">12 stron · zaktualizowano dziś</nx-card>
      <nx-card heading="Workspace: Projekt" interactive>5 kart w 2 grupach</nx-card>
    </section>
    <section class="specimen" data-specimen="tabs">
      <h2>Karty ustawień</h2>
      <nx-tabs id="tabs" label="Ustawienia" selected="general">
        <p slot="general">Ustawienia ogólne przeglądarki.</p>
        <p slot="privacy">Prywatność.</p>
        <p slot="sync">Synchronizacja.</p>
      </nx-tabs>
    </section>
    <section class="specimen" data-specimen="feedback">
      <h2>Informacja zwrotna</h2>
      <nx-progress label="Wysyłanie pliku" value="40"></nx-progress>
      <nx-badge>Nowe</nx-badge>
      <nx-badge tone="success">Zsynchronizowano</nx-badge>
      <nx-badge tone="warning">Wstrzymano</nx-badge>
      <nx-badge tone="danger">Błąd</nx-badge>
      <nx-avatar name="Anna Kowalska"></nx-avatar>
      <nx-avatar name="Jan Nowak" size="large"></nx-avatar>
      <nx-spinner></nx-spinner>
      <nx-empty-state
        heading="Brak pobranych plików"
        description="Pobrane pliki pojawią się tutaj."
      ></nx-empty-state>
    </section>
    <section
      class="specimen"
      data-specimen="side-panel"
      style="height: 260px; justify-content: flex-end; padding: 0; overflow: hidden;"
    >
      <nx-side-panel heading="Asystent" open width="320">Zapytaj o bieżącą stronę.</nx-side-panel>
    </section>
    <section class="specimen toast-stage" data-specimen="toasts">
      <h2>Powiadomienia</h2>
      <nx-toast-region id="toasts"></nx-toast-region>
    </section>
    <nx-dialog id="dialog" heading="Usunąć plik?"
      >Plik trafi do kosza na 30 dni.<nx-button slot="actions" variant="danger"
        >Usuń</nx-button
      ></nx-dialog
    >
    <nx-menu id="menu" label="Akcje karty">
      <nx-menu-item value="reload" shortcut="Ctrl+R">Odśwież</nx-menu-item>
      <nx-menu-item value="pin" disabled>Przypnij</nx-menu-item>
      <nx-menu-item value="close" danger>Zamknij</nx-menu-item>
    </nx-menu>
  `,
  document.getElementById('root') as HTMLElement,
);

const tabs = document.getElementById('tabs') as NxTabs;
tabs.tabs = [
  { id: 'general', label: 'Ogólne' },
  { id: 'privacy', label: 'Prywatność' },
  { id: 'sync', label: 'Synchronizacja' },
];
const toasts = document.getElementById('toasts') as NxToastRegion;
toasts.show('Zapisano w kolekcji', 'success');
toasts.show('Nie udało się wysłać pliku', 'danger');

// Sterowanie z testów Playwright: otwarcie nakładek w top layer.
Object.assign(window, {
  openDialog: () => (document.getElementById('dialog') as NxDialog).show(),
  openMenu: () => (document.getElementById('menu') as NxMenu).openAt({ x: 24, y: 24 }),
});
document.body.dataset.ready = 'true';
