// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/message-list/message-list.tsx
// Responsibility:   Implements message-list.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef } from "react";
import { Button } from "@nexus/design-react";
import type { Message } from "../../api/types.ts";
import type { PendingMessage } from "../../state/thread.ts";
import { MessageItem, type MessageActions } from "../message-item/message-item.tsx";
import { PendingItem } from "../pending-item/pending-item.tsx";
import "./message-list.css";

/** Interfejs opisuje właściwości listy wiadomości. */
export interface MessageListProps extends MessageActions {
  messages: readonly Message[];
  pending: readonly PendingMessage[];
  hasOlder: boolean;
  me: string | undefined;
  group: boolean;
  names: ReadonlyMap<string, string>;
  /** Pole podaje najwyższy `seq` przeczytany przez inne konta (potwierdzenia odczytu). */
  readSeq: number;
  onLoadOlder: () => void;
  onRetry: (clientMsgId: string) => void;
  onDiscard: (clientMsgId: string) => void;
}

const DAY = new Intl.DateTimeFormat("pl-PL", { weekday: "long", day: "numeric", month: "long" });

function dayKey(iso: string): string {
  return new Date(iso).toDateString();
}

/** Komponent pokazuje wątek wiadomości z podziałem na dni, wiadomości wysyłane i wczytywanie starszych. */
export function MessageList(props: MessageListProps) {
  const { messages, pending, hasOlder, me, onLoadOlder } = props;
  const end = useRef<HTMLDivElement>(null);
  const count = messages.length + pending.length;
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: "end" });
  }, [count]);
  const lastOwn = [...messages].reverse().find((message) => message.sender_id === me && message.deleted_at === null);
  return (
    <section className="message-list" aria-label="Wiadomości" aria-live="polite" aria-relevant="additions">
      {hasOlder && (
        <div className="message-list-older">
          <Button variant="ghost" size="sm" onClick={onLoadOlder}>
            Wczytaj starsze wiadomości
          </Button>
        </div>
      )}
      {messages.length === 0 && pending.length === 0 && (
        <p className="message-list-empty">Nie ma jeszcze wiadomości. Napisz pierwszą.</p>
      )}
      <ol className="message-list-items">
        {messages.map((message, index) => {
          const previous = messages[index - 1];
          const newDay = previous === undefined || dayKey(previous.created_at) !== dayKey(message.created_at);
          return (
            <li key={message.id} className="message-list-row">
              {newDay && <p className="message-list-day">{DAY.format(new Date(message.created_at))}</p>}
              <MessageItem
                {...props}
                message={message}
                own={message.sender_id === me}
                showSender={props.group && (newDay || previous?.sender_id !== message.sender_id)}
                read={message.id === lastOwn?.id && props.readSeq >= message.seq}
              />
            </li>
          );
        })}
        {pending.map((item) => (
          <li key={item.clientMsgId} className="message-list-row">
            <PendingItem item={item} onRetry={props.onRetry} onDiscard={props.onDiscard} />
          </li>
        ))}
      </ol>
      <div ref={end} />
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
