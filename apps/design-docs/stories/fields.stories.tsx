// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/fields.stories.tsx
// Responsibility:   Implements fields.stories.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Checkbox, Switch, TextField } from "@nexus/design-react";

const meta = { title: "React/Form fields" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

export const TextInput: Story = {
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

export const FieldWithError: Story = {
  render: () => (
    <TextField
      label="Adres e-mail"
      value="anna.kowalska"
      onChange={() => undefined}
      error="Podaj adres w formacie nazwa@domena.pl."
    />
  ),
};

export const Toggle: Story = {
  render: () => {
    const [checked, setChecked] = useState(true);
    return <Switch label="Powiadomienia e-mail" checked={checked} onChange={setChecked} />;
  },
};

export const Choice: Story = {
  render: () => {
    const [checked, setChecked] = useState(false);
    return <Checkbox label="Akceptuję regulamin" checked={checked} onChange={setChecked} />;
  },
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
