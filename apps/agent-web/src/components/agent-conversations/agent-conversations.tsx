// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/agent-conversations/agent-conversations.tsx
// Responsibility:   Implements agent-conversations.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { EmptyState, IconButton } from "@nexus/design-react";
import { IconAgent, IconChatNew } from "@nexus/design-icons/react";
import type { Conversation } from "../../api/types.ts";
import { conversationHash } from "../../route.ts";
import "./agent-conversations.css";

/** Interfejs opisuje właściwości panelu rozmów z agentem. */
export interface AgentConversationsProps {
  conversations: Conversation[] | null;
  selectedId: string | null;
  onNew: () => void;
}

const DAY = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "short" });
const TIME = new Intl.DateTimeFormat("pl-PL", { hour: "2-digit", minute: "2-digit" });

/** Funkcja zwraca krótki czas ostatniej aktywności: godzinę dla dzisiejszej, dzień dla starszej. */
export function shortTime(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  return date.toDateString() === now.toDateString() ? TIME.format(date) : DAY.format(date);
}

function renderList(conversations: Conversation[], selectedId: string | null) {
  return (
    <ul className="agent-conversations-list">
      {conversations.map((conversation) => (
        <li key={conversation.id}>
          <a
            className="agent-conversations-item"
            href={conversationHash(conversation.id)}
            aria-current={conversation.id === selectedId ? "page" : undefined}
          >
            <span className="agent-conversations-title">{conversation.title}</span>
            <span className="agent-conversations-meta">
              {conversation.active && <span className="agent-conversations-active">pracuje</span>}
              <time dateTime={conversation.updated_at}>{shortTime(conversation.updated_at)}</time>
            </span>
          </a>
        </li>
      ))}
    </ul>
  );
}

/** Komponent pokazuje rozmowy konta od najnowszej i przycisk nowej rozmowy. */
export function AgentConversations({ conversations, selectedId, onNew }: AgentConversationsProps) {
  return (
    <section className="agent-conversations" aria-labelledby="agent-conversations-heading">
      <header className="agent-conversations-toolbar">
        <h1 id="agent-conversations-heading" className="agent-conversations-heading">
          Agent
        </h1>
        <IconButton icon={<IconChatNew size={20} />} label="Nowa rozmowa" onClick={onNew} />
      </header>
      {conversations !== null && conversations.length === 0 && (
        <EmptyState
          icon={<IconAgent size={32} />}
          title="Brak rozmów"
          description="Opisz zadanie, a agent zaplanuje kroki i wykona je narzędziami."
          headingLevel={2}
          primaryAction={{ label: "Nowa rozmowa", onSelect: onNew }}
        />
      )}
      {conversations !== null && conversations.length > 0 && renderList(conversations, selectedId)}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
