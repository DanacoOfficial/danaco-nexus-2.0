import type { Meta, StoryObj } from "@storybook/react-vite";
import { Dialog } from "@nexus/design-react";

const meta = { title: "React/Okna" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

export const OknoPotwierdzenia: Story = {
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
