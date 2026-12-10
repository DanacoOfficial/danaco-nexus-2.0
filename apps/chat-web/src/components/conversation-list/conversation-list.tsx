// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/conversation-list/conversation-list.tsx
// Responsibility:   Implements conversation-list.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Avatar } from "@nexus/design-react";
import type { Conversation } from "../../api/types.ts";
import { conversationTitle, fullTime, previewText, shortTime } from "../../format.ts";
import { routeHash } from "../../route.ts";
import "./conversation-list.css";

/** Interfejs opisuje właściwości listy rozmów. */
export interface ConversationListProps {
  items: readonly Conversation[];
  activeId: string | undefined;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
}

const MAX_COUNT = 99;

function stateLabel(item: Conversation): string | undefined {
  if (item.state === "request") return "Prośba o rozmowę";
  if (item.closed) return "Grupa zamknięta";
  return undefined;
}

/** Komponent pokazuje rozmowy od najnowszej wiadomości z licznikiem nieprzeczytanych. */
export function ConversationList({ items, activeId, me, names }: ConversationListProps) {
  return (
    <ul className="conversation-list" aria-label="Rozmowy">
      {items.map((item) => {
        const title = conversationTitle(item, me, names);
        const label = stateLabel(item);
        return (
          <li key={item.id}>
            <a
              className="conversation-list-item"
              data-unread={item.unread_count > 0 ? "true" : undefined}
              href={routeHash({ view: "conversation", id: item.id, seq: undefined })}
              aria-current={item.id === activeId ? "page" : undefined}
            >
              <Avatar name={title} size="md" />
              <span className="conversation-list-text">
                <span className="conversation-list-heading">
                  <span className="conversation-list-title">{title}</span>
                  {label !== undefined && <span className="conversation-list-state">{label}</span>}
                </span>
                <span className="conversation-list-preview">{previewText(item, me, names)}</span>
              </span>
              <span className="conversation-list-meta">
                {item.last_message_at !== null && (
                  <time dateTime={item.last_message_at} title={fullTime(item.last_message_at)}>
                    {shortTime(item.last_message_at)}
                  </time>
                )}
                {item.unread_count > 0 && (
                  <span className="conversation-list-unread" title={`Nieprzeczytane: ${String(item.unread_count)}`}>
                    <span className="conversation-list-hidden">Nieprzeczytane: </span>
                    {item.unread_count > MAX_COUNT ? `${String(MAX_COUNT)}+` : item.unread_count}
                  </span>
                )}
              </span>
            </a>
          </li>
        );
      })}
    </ul>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
