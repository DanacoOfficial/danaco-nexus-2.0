// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Avatar, Badge, EmptyState, Progress, Tabs, type TabItem } from "@nexus/design-react";

const meta = { title: "React/Dane i stany" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

type View = "all" | "unread";
const VIEWS: readonly TabItem<View>[] = [
  { value: "all", label: "Wszystkie", count: 3 },
  { value: "unread", label: "Nieprzeczytane" },
];

export const Zakladki: Story = {
  render: () => {
    const [view, setView] = useState<View>("all");
    return <Tabs label="Widok wiadomości" items={VIEWS} value={view} onChange={setView} />;
  },
};

export const Znaczniki: Story = {
  render: () => (
    <div style={{ display: "flex", gap: "var(--nx-space-3)", alignItems: "center" }}>
      <Avatar name="Anna Kowalska" />
      <Badge tone="success">Aktywne</Badge>
      <Badge tone="warning">Oczekuje</Badge>
      <Badge tone="ai">Asystent</Badge>
    </div>
  ),
};

export const PustyStan: Story = {
  render: () => (
    <EmptyState title="Brak wiadomości" description="Nowe wiadomości pojawią się tutaj." />
  ),
};

export const Postep: Story = {
  render: () => <Progress label="Wysyłanie plików" value={60} />,
};
