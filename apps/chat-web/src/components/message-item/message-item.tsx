// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/message-item/message-item.tsx
// Responsibility:   Implements message-item.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { IconButton, Menu, type MenuItemData } from "@nexus/design-react";
import { IconMoreHorizontal } from "@nexus/design-icons/react";
import type { Message } from "../../api/types.ts";
import { fullTime, messageTime, personLabel } from "../../format.ts";
import "./message-item.css";

/** Interfejs opisuje działania dostępne z menu wiadomości. */
export interface MessageActions {
  onEdit: (message: Message) => void;
  onDelete: (message: Message, scope: "me" | "all") => void;
  onReport: (message: Message) => void;
}

/** Interfejs opisuje właściwości wiadomości w wątku. */
export interface MessageItemProps extends MessageActions {
  message: Message;
  own: boolean;
  showSender: boolean;
  read: boolean;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
}

function menuItems({ message, own, onEdit, onDelete, onReport }: MessageItemProps): MenuItemData[] {
  const hide = { id: "hide", label: "Usuń u mnie", onSelect: () => onDelete(message, "me") };
  if (!own) return [hide, { id: "report", label: "Zgłoś", onSelect: () => onReport(message) }];
  return [
    { id: "edit", label: "Edytuj", onSelect: () => onEdit(message) },
    hide,
    { id: "delete", label: "Usuń u wszystkich", destructive: true, onSelect: () => onDelete(message, "all") },
  ];
}

function renderMeta(message: Message, deleted: boolean, read: boolean) {
  return (
    <p className="message-item-meta">
      <time dateTime={message.created_at} title={fullTime(message.created_at)}>
        {messageTime(message.created_at)}
      </time>
      {message.edited_at !== null && !deleted && <span>edytowano</span>}
      {read && <span>Przeczytano</span>}
    </p>
  );
}

/** Komponent pokazuje jedną wiadomość: nadawcę, treść, czas, oznaczenia edycji i odczytu oraz menu. */
export function MessageItem(props: MessageItemProps) {
  const { message, own, showSender, read, me, names } = props;
  const deleted = message.deleted_at !== null;
  return (
    <article className="message-item" data-own={own ? "true" : undefined} aria-label={`Wiadomość od: ${personLabel(message.sender_id, me, names)}`}>
      {showSender && !own && <p className="message-item-sender">{personLabel(message.sender_id, me, names)}</p>}
      <div className="message-item-bubble" data-deleted={deleted ? "true" : undefined}>
        <p className="message-item-body">{deleted ? "Wiadomość usunięta" : message.body}</p>
        {renderMeta(message, deleted, read)}
      </div>
      {!deleted && (
        <div className="message-item-actions">
          <Menu
            label="Działania wiadomości"
            align={own ? "end" : "start"}
            trigger={<IconButton icon={<IconMoreHorizontal size={16} />} label="Działania wiadomości" variant="ghost" size="sm" />}
            items={menuItems(props)}
          />
        </div>
      )}
    </article>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
