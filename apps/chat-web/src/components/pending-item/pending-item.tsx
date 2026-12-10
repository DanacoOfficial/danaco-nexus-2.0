// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/pending-item/pending-item.tsx
// Responsibility:   Implements pending-item.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Button } from "@nexus/design-react";
import type { PendingMessage } from "../../state/thread.ts";
import "./pending-item.css";

/** Interfejs opisuje właściwości wiadomości wysyłanej z tego urządzenia. */
export interface PendingItemProps {
  item: PendingMessage;
  onRetry: (clientMsgId: string) => void;
  onDiscard: (clientMsgId: string) => void;
}

/** Komponent pokazuje wiadomość w drodze do serwera albo niewysłaną z przyciskami ponowienia i odrzucenia. */
export function PendingItem({ item, onRetry, onDiscard }: PendingItemProps) {
  return (
    <article className="pending-item" data-failed={item.failed ? "true" : undefined} aria-label="Wiadomość wysyłana">
      <p className="pending-item-body">{item.body}</p>
      {item.failed ? (
        <p className="pending-item-status" role="alert">
          Nie wysłano.
          <Button variant="ghost" size="sm" onClick={() => onRetry(item.clientMsgId)}>
            Ponów
          </Button>
          <Button variant="ghost" size="sm" onClick={() => onDiscard(item.clientMsgId)}>
            Odrzuć
          </Button>
        </p>
      ) : (
        <p className="pending-item-status">Wysyłanie…</p>
      )}
    </article>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
