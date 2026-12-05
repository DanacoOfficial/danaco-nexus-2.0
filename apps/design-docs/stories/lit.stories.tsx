// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/lit.stories.tsx
// Responsibility:   Implements lit.stories.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html } from "lit";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { LitView } from "./lit-view.tsx";

const meta = { title: "Lit/Nx elements" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

export const Buttons: Story = {
  render: () => (
    <LitView
      template={html`<div style="display: flex; gap: var(--nx-space-3); flex-wrap: wrap">
        <nx-button variant="primary">Zapisz</nx-button>
        <nx-button variant="secondary">Anuluj</nx-button>
        <nx-button variant="danger">Usuń</nx-button>
        <nx-button variant="primary" loading loading-label="Zapisuję">Zapisz</nx-button>
        <nx-button disabled disabled-reason="Uzupełnij wymagane pola.">Wyślij</nx-button>
      </div>`}
    />
  ),
};

export const FormFields: Story = {
  render: () => (
    <LitView
      template={html`<div style="display: grid; gap: var(--nx-space-4); max-width: 24rem">
        <nx-text-field label="Adres e-mail" type="email" autocomplete="username"></nx-text-field>
        <nx-password-field label="Hasło"></nx-password-field>
        <nx-switch label="Powiadomienia e-mail" checked></nx-switch>
        <nx-checkbox label="Akceptuję regulamin"></nx-checkbox>
      </div>`}
    />
  ),
};

export const DataAndStates: Story = {
  render: () => (
    <LitView
      template={html`<div style="display: grid; gap: var(--nx-space-4)">
        <div style="display: flex; gap: var(--nx-space-3); align-items: center">
          <nx-avatar name="Anna Kowalska"></nx-avatar>
          <nx-badge tone="success">Aktywne</nx-badge>
          <nx-badge tone="warning">Oczekuje</nx-badge>
          <nx-badge tone="ai">Asystent</nx-badge>
        </div>
        <nx-empty-state
          heading="Brak wiadomości"
          description="Nowe wiadomości pojawią się tutaj."
        ></nx-empty-state>
      </div>`}
    />
  ),
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
