// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/inbox-panel/inbox-panel.tsx
// Responsibility:   Implements inbox-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { Button, EmptyState, IconButton, Skeleton, Tabs } from "@nexus/design-react";
import { IconPlus, IconSettings } from "@nexus/design-icons/react";
import type { Conversation } from "../../api/types.ts";
import { routeHash } from "../../route.ts";
import type { LoadState } from "../../state/use-inbox.ts";
import { ConversationList } from "../conversation-list/conversation-list.tsx";
import "./inbox-panel.css";

/** Interfejs opisuje właściwości panelu listy rozmów. */
export interface InboxPanelProps {
  items: readonly Conversation[];
  state: LoadState;
  activeId: string | undefined;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
  onNew: () => void;
  onRetry: () => void;
}

type Folder = "inbox" | "archive";

const FOLDERS: readonly { value: Folder; label: string }[] = [
  { value: "inbox", label: "Rozmowy" },
  { value: "archive", label: "Archiwum" },
];

function renderContent(props: InboxPanelProps, folder: Folder) {
  const { items, state, activeId, me, names, onNew, onRetry } = props;
  if (state === "loading") return <Skeleton shape="text" lines={5} className="inbox-panel-loading" />;
  if (state === "error") {
    return (
      <EmptyState
        variant="error"
        headingLevel={2}
        title="Nie udało się wczytać rozmów"
        primaryAction={{ label: "Spróbuj ponownie", onSelect: onRetry }}
      />
    );
  }
  const visible = items.filter((item) => item.archived === (folder === "archive"));
  if (visible.length === 0) {
    return folder === "archive" ? (
      <EmptyState headingLevel={2} title="Archiwum jest puste" description="Zarchiwizowane rozmowy pojawią się tutaj." />
    ) : (
      <EmptyState
        variant="first-run"
        headingLevel={2}
        title="Nie masz jeszcze rozmów"
        description="Napisz do osoby z kontem Nexus albo załóż grupę."
        primaryAction={{ label: "Nowa rozmowa", onSelect: onNew }}
      />
    );
  }
  return <ConversationList items={visible} activeId={activeId} me={me} names={names} />;
}

/** Komponent pokazuje pasek z nową rozmową i ustawieniami, przełącznik archiwum oraz listę rozmów. */
export function InboxPanel(props: InboxPanelProps) {
  const [folder, setFolder] = useState<Folder>("inbox");
  return (
    <div className="inbox-panel">
      <div className="inbox-panel-toolbar">
        <h2 className="inbox-panel-title">Czat</h2>
        <a className="inbox-panel-settings" href={routeHash({ view: "settings" })} aria-label="Ustawienia czatu">
          <IconSettings size={20} />
        </a>
        <IconButton icon={<IconPlus size={20} />} label="Nowa rozmowa" variant="ghost" onClick={props.onNew} />
      </div>
      <Tabs label="Foldery rozmów" items={FOLDERS} value={folder} onChange={setFolder} />
      <div className="inbox-panel-content">{renderContent(props, folder)}</div>
      <div className="inbox-panel-footer">
        <Button variant="primary" onClick={props.onNew} className="inbox-panel-new">
          Nowa rozmowa
        </Button>
      </div>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
