// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/use-mark-read.ts
// Responsibility:   Implements use-mark-read.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState } from "react";
import type { ChatApi } from "../api/client.ts";

function useVisible(): boolean {
  const [visible, setVisible] = useState(() => document.visibilityState === "visible");
  useEffect(() => {
    const follow = () => setVisible(document.visibilityState === "visible");
    document.addEventListener("visibilitychange", follow);
    return () => document.removeEventListener("visibilitychange", follow);
  }, []);
  return visible;
}

/** Hook oznacza rozmowę jako przeczytaną do `latestSeq`, gdy karta jest widoczna; wynik trafia do `onRead`. */
export function useMarkRead(
  api: ChatApi,
  conversationId: string,
  latestSeq: number,
  readSeq: number,
  onRead: (seq: number) => void,
): void {
  const visible = useVisible();
  const sent = useRef(0);
  useEffect(() => {
    sent.current = 0;
  }, [conversationId]);
  useEffect(() => {
    if (!visible || latestSeq <= readSeq || latestSeq <= sent.current) return;
    sent.current = latestSeq;
    api.read(conversationId, latestSeq).then(
      (result) => onRead(result.last_read_seq),
      () => {
        sent.current = 0;
      },
    );
  }, [api, conversationId, latestSeq, readSeq, visible, onRead]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
