import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "@nexus/design-react";

const meta = {
  title: "React/Przycisk",
  component: Button,
  args: { children: "Zapisz", variant: "primary" },
  argTypes: { variant: { options: ["primary", "secondary", "ghost", "danger", "ai"] } },
} satisfies Meta<typeof Button>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Podstawowy: Story = {};
export const Wtorny: Story = { args: { variant: "secondary", children: "Anuluj" } };
export const Niebezpieczny: Story = { args: { variant: "danger", children: "Usuń" } };
export const Ladowanie: Story = { args: { loading: true, loadingLabel: "Zapisuję" } };
export const Wylaczony: Story = {
  args: { disabled: true, disabledReason: "Uzupełnij wymagane pola.", children: "Wyślij" },
};
