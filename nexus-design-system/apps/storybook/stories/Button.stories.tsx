import type { Meta, StoryObj } from '@storybook/react-vite';
import { Button } from '@nexus/react';

const meta = {
  title: 'Komponenty/Button',
  component: Button,
  args: { children: 'Zapisz', variant: 'primary', size: 'medium', disabled: false },
  argTypes: {
    variant: { control: 'inline-radio', options: ['primary', 'secondary', 'ghost', 'danger'] },
    size: { control: 'inline-radio', options: ['small', 'medium', 'large'] },
  },
} satisfies Meta<typeof Button>;
export default meta;
type Story = StoryObj<typeof meta>;

export const React: Story = {};

export const Warianty: Story = {
  render: () => (
    <div style={{ display: 'flex', gap: 12 }}>
      <Button variant="primary">Zapisz</Button>
      <Button variant="secondary">Anuluj</Button>
      <Button variant="ghost">Więcej</Button>
      <Button variant="danger">Usuń</Button>
      <Button variant="primary" disabled>
        Wyłączony
      </Button>
    </div>
  ),
};

export const Lit: Story = {
  render: (args) => (
    <nx-button variant={args.variant} size={args.size} disabled={args.disabled || undefined}>
      {args.children}
    </nx-button>
  ),
};
