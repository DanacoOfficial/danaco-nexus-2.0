// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/thread-header/thread-header.tsx
// Responsibility:   Implements thread-header.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Avatar, IconButton, Menu, type MenuItemData } from "@nexus/design-react";
import { IconArrowLeft, IconMoreVertical } from "@nexus/design-icons/react";
import type { Conversation } from "../../api/types.ts";
import { routeHash } from "../../route.ts";
import "./thread-header.css";

/** Typ opisuje działanie wybrane z menu rozmowy. */
export type ThreadCommand = "members" | "rename" | "mute" | "unmute" | "archive" | "block" | "report" | "leave";

/** Interfejs opisuje właściwości nagłówka rozmowy. */
export interface ThreadHeaderProps {
  conversation: Conversation;
  title: string;
  subtitle: string;
  onCommand: (command: ThreadCommand) => void;
}

function commands(conversation: Conversation): MenuItemData[] {
  const group = conversation.kind === "group";
  const muted = conversation.muted_until !== null && new Date(conversation.muted_until) > new Date();
  const items: MenuItemData[] = [];
  if (group) items.push({ id: "members", label: "Członkowie" });
  if (group && conversation.role !== "member" && !conversation.closed) items.push({ id: "rename", label: "Zmień nazwę" });
  items.push(muted ? { id: "unmute", label: "Włącz powiadomienia" } : { id: "mute", label: "Wycisz na 8 godzin" });
  items.push({ id: "archive", label: conversation.archived ? "Przywróć z archiwum" : "Archiwizuj" });
  if (!group) items.push({ id: "block", label: "Zablokuj" }, { id: "report", label: "Zgłoś" });
  items.push({ id: "leave", label: group ? leaveLabel(conversation) : "Ukryj rozmowę", destructive: true });
  return items;
}

function leaveLabel(conversation: Conversation): string {
  return conversation.role === "owner" ? "Zamknij grupę" : "Opuść grupę";
}

/** Komponent pokazuje tytuł rozmowy, stan rozmówców i menu działań na rozmowie. */
export function ThreadHeader({ conversation, title, subtitle, onCommand }: ThreadHeaderProps) {
  const items = commands(conversation).map((item) => ({ ...item, onSelect: () => onCommand(item.id as ThreadCommand) }));
  return (
    <header className="thread-header">
      <a className="thread-header-back" href={routeHash({ view: "inbox" })} aria-label="Wróć do listy rozmów">
        <IconArrowLeft size={20} />
      </a>
      <Avatar name={title} size="md" />
      <div className="thread-header-text">
        <h1 className="thread-header-title">{title}</h1>
        <p className="thread-header-subtitle" aria-live="polite">
          {subtitle}
        </p>
      </div>
      <Menu
        label="Działania rozmowy"
        align="end"
        trigger={<IconButton icon={<IconMoreVertical size={20} />} label="Działania rozmowy" variant="ghost" />}
        items={items}
      />
    </header>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
