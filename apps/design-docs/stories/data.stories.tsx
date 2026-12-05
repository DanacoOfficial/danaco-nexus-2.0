// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/data.stories.tsx
// Responsibility:   Implements data.stories.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";
import { Avatar, Badge, EmptyState, Progress, Tabs, type TabItem } from "@nexus/design-react";

const meta = { title: "React/Data and states" } satisfies Meta;

export default meta;
type Story = StoryObj<typeof meta>;

type View = "all" | "unread";
const VIEWS: readonly TabItem<View>[] = [
  { value: "all", label: "Wszystkie", count: 3 },
  { value: "unread", label: "Nieprzeczytane" },
];

export const TabList: Story = {
  render: () => {
    const [view, setView] = useState<View>("all");
    return <Tabs label="Widok wiadomości" items={VIEWS} value={view} onChange={setView} />;
  },
};

export const Tags: Story = {
  render: () => (
    <div style={{ display: "flex", gap: "var(--nx-space-3)", alignItems: "center" }}>
      <Avatar name="Anna Kowalska" />
      <Badge tone="success">Aktywne</Badge>
      <Badge tone="warning">Oczekuje</Badge>
      <Badge tone="ai">Asystent</Badge>
    </div>
  ),
};

export const Empty: Story = {
  render: () => (
    <EmptyState title="Brak wiadomości" description="Nowe wiadomości pojawią się tutaj." />
  ),
};

export const ProgressBar: Story = {
  render: () => <Progress label="Wysyłanie plików" value={60} />,
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
