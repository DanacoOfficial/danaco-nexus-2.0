import type { Meta, StoryObj } from '@storybook/react-vite';
import { useState } from 'react';
import { Avatar, Badge, Button, Card, EmptyState, Progress, Spinner, Tabs } from '@nexus/react';

const meta = { title: 'Komponenty/Prezentacja' } satisfies Meta;
export default meta;
type Story = StoryObj<typeof meta>;

export const Karty: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: 16, gridTemplateColumns: 'repeat(2, 260px)' }}>
      <Card heading="Kolekcja: Podróże">12 stron · zaktualizowano dziś</Card>
      <Card heading="Workspace: Projekt" interactive>
        5 kart w 2 grupach
      </Card>
    </div>
  ),
};

function TabsDemo() {
  const [selected, setSelected] = useState('general');
  return (
    <Tabs
      label="Ustawienia"
      selected={selected}
      onChange={setSelected}
      tabs={[
        { id: 'general', label: 'Ogólne' },
        { id: 'privacy', label: 'Prywatność' },
        { id: 'sync', label: 'Synchronizacja' },
      ]}
    >
      {(id) => <p>Zawartość karty: {id}</p>}
    </Tabs>
  );
}
export const KartyUstawien: Story = { render: () => <TabsDemo /> };

export const InformacjaZwrotna: Story = {
  render: () => (
    <div style={{ display: 'grid', gap: 16, maxWidth: 480 }}>
      <Progress label="Wysyłanie pliku" value={40} />
      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        <Badge>Nowe</Badge>
        <Badge tone="success">Zsynchronizowano</Badge>
        <Badge tone="warning">Wstrzymano</Badge>
        <Badge tone="danger">Błąd</Badge>
        <Avatar name="Anna Kowalska" />
        <Spinner />
      </div>
      <EmptyState
        heading="Brak pobranych plików"
        description="Pobrane pliki pojawią się tutaj."
        actions={<Button variant="primary">Otwórz folder</Button>}
      />
    </div>
  ),
};
