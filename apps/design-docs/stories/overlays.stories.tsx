// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/overlays.stories.tsx
// Responsibility:   Implements overlays.stories.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Dialog } from "@nexus/design-react";

const meta = { title: "React/Dialogs" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

export const ConfirmationDialog: Story = {
  render: () => (
    <Dialog
      open
      onOpenChange={() => undefined}
      variant="destructive"
      title="Usunąć wiadomość?"
      description="Wiadomość trafi do kosza i zostanie usunięta po 30 dniach."
      confirmLabel="Usuń"
      onConfirm={() => undefined}
    />
  ),
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
