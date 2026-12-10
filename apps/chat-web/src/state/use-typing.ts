// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/use-typing.ts
// Responsibility:   Implements use-typing.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useRef, useState } from "react";
import { PROTOCOL_VERSION } from "../protocol/frames.ts";
import { useFrames, useLive } from "../live/use-live.ts";

/** Wpis „pisze…” znika po tylu milisekundach bez odświeżenia (jak `chat:typing:*` na serwerze). */
export const TYPING_TTL_MS = 8000;
/** Klient ponawia ramkę `typing` najwyżej co tyle milisekund. */
export const TYPING_RESEND_MS = 3000;

/** Hook zwraca konta, które piszą w rozmowie, oraz funkcję zgłaszającą własne pisanie. */
export function useTyping(conversationId: string): { typists: string[]; notify: (active: boolean) => void } {
  const hub = useLive();
  const [typists, setTypists] = useState<Map<string, number>>(new Map());
  const lastSent = useRef(0);
  useFrames((frame) => {
    if (frame.type !== "typing" || frame.data.conversation_id !== conversationId) return;
    const user = frame.data.user_id;
    if (user === undefined) return;
    setTypists((previous) => {
      const next = new Map(previous);
      if (frame.data.state === "started") next.set(user, Date.now() + TYPING_TTL_MS);
      else next.delete(user);
      return next;
    });
  });
  useEffect(() => {
    const timer = setInterval(() => {
      setTypists((previous) => {
        const now = Date.now();
        const next = new Map([...previous].filter(([, until]) => until > now));
        return next.size === previous.size ? previous : next;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, []);
  const notify = useCallback(
    (active: boolean) => {
      const now = Date.now();
      if (active && now - lastSent.current < TYPING_RESEND_MS) return;
      lastSent.current = active ? now : 0;
      hub.trySend({
        v: PROTOCOL_VERSION,
        type: "typing",
        data: { conversation_id: conversationId, state: active ? "started" : "stopped" },
      });
    },
    [conversationId, hub],
  );
  return { typists: [...typists.keys()], notify };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
