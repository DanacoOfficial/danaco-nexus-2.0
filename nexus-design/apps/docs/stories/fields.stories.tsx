import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Checkbox, Switch, TextField } from "@nexus/design-react";

const meta = { title: "React/Pola formularza" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

export const PoleTekstowe: Story = {
  render: () => {
    const [value, setValue] = useState("");
    return (
      <TextField
        label="Adres e-mail"
        type="email"
        autoComplete="username"
        description="Na ten adres wyślemy potwierdzenie."
        value={value}
        onChange={setValue}
      />
    );
  },
};

export const PoleZBledem: Story = {
  render: () => (
    <TextField
      label="Adres e-mail"
      value="anna.kowalska"
      onChange={() => undefined}
      error="Podaj adres w formacie nazwa@domena.pl."
    />
  ),
};

export const Przelacznik: Story = {
  render: () => {
    const [checked, setChecked] = useState(true);
    return <Switch label="Powiadomienia e-mail" checked={checked} onChange={setChecked} />;
  },
};

export const PoleWyboru: Story = {
  render: () => {
    const [checked, setChecked] = useState(false);
    return <Checkbox label="Akceptuję regulamin" checked={checked} onChange={setChecked} />;
  },
};
