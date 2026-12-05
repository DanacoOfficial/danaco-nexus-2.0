// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/button.stories.tsx
// Responsibility:   Implements button.stories.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "@nexus/design-react";

const meta = {
  title: "React/Button",
  component: Button,
  args: { children: "Zapisz", variant: "primary" },
  argTypes: { variant: { options: ["primary", "secondary", "ghost", "danger", "ai"] } },
} satisfies Meta<typeof Button>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Basic: Story = {};
export const Wtorny: Story = { args: { variant: "secondary", children: "Anuluj" } };
export const Niebezpieczny: Story = { args: { variant: "danger", children: "Usuń" } };
export const Ladowanie: Story = { args: { loading: true, loadingLabel: "Zapisuję" } };
export const Disabled: Story = {
  args: { disabled: true, disabledReason: "Uzupełnij wymagane pola.", children: "Wyślij" },
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
