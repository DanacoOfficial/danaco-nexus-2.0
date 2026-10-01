import type { Meta, StoryObj } from '@storybook/react-vite';
import { useState } from 'react';
import { Checkbox, Switch, TextField } from '@nexus/react';

const meta = { title: 'Komponenty/Formularze' } satisfies Meta;
export default meta;
type Story = StoryObj<typeof meta>;

export const PoleTekstowe: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: 16, maxWidth: 320 }}>
      <TextField label="Adres e-mail" hint="Na ten adres wyślemy link" type="email" />
      <TextField label="Hasło" type="password" error="Hasło jest za krótkie" />
    </div>
  ),
};

function Toggles() {
  const [sync, setSync] = useState(true);
  const [remember, setRemember] = useState(false);
  return (
    <div style={{ display: 'flex', gap: 16 }}>
      <Switch label="Synchronizacja" checked={sync} onChange={setSync} />
      <Checkbox label="Zapamiętaj" checked={remember} onChange={setRemember} />
    </div>
  );
}

export const Przelaczniki: Story = { render: () => <Toggles /> };

export const Lit: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: 16, maxWidth: 320 }}>
      <nx-text-field
        label="Adres e-mail"
        hint="Na ten adres wyślemy link"
        type="email"
      ></nx-text-field>
      <nx-switch label="Synchronizacja" checked></nx-switch>
      <nx-checkbox label="Zapamiętaj"></nx-checkbox>
    </div>
  ),
};
