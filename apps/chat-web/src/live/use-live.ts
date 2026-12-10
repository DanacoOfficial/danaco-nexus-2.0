// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/live/use-live.ts
// Responsibility:   Implements use-live.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createContext, useContext, useEffect, useRef, useState } from "react";
import type { ServerFrame } from "../protocol/frames.ts";
import type { LiveHub, LiveStatus } from "./live-hub.ts";

/** Kontekst udostępnia połączenie z brokerem widokom aplikacji. */
export const LiveContext = createContext<LiveHub | null>(null);

/** Hook zwraca połączenie z brokerem z kontekstu `LiveContext`. */
export function useLive(): LiveHub {
  const hub = useContext(LiveContext);
  if (hub === null) throw new Error("Brak LiveContext nad komponentem.");
  return hub;
}

/** Hook zwraca bieżący stan połączenia i odświeża komponent przy każdej zmianie. */
export function useLiveStatus(): LiveStatus {
  const hub = useLive();
  const [status, setStatus] = useState(hub.status);
  useEffect(() => hub.watch(setStatus), [hub]);
  return status;
}

/** Hook przekazuje ramki serwera do `listener`; najnowsza funkcja jest używana bez ponownej subskrypcji. */
export function useFrames(listener: (frame: ServerFrame) => void): void {
  const hub = useLive();
  const latest = useRef(listener);
  latest.current = listener;
  useEffect(() => hub.subscribe((frame) => latest.current(frame)), [hub]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
